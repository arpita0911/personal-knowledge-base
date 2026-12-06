"""Retrieval: dense (vector store), sparse (SQLite FTS5 BM25), hybrid (reciprocal rank fusion) and optional reranking.

Every candidate is hydrated from SQLite, which only returns chunks of ACTIVE document versions: stale vectors are ignored."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Sequence

from pkb.db import Database
from pkb.embeddings import Embedder
from pkb.models import Passage
from pkb.rerank import Reranker
from pkb.textutil import content_terms, expand_abbreviations
from pkb.vectorstore import VectorStore


# A cross-encoder trained on web search can score every passage of a grade card or a resume near zero. Such scores are noise, and
# sorting by them would throw away the (better) hybrid order, so the reranker only reorders when it finds a passage it believes in.
RERANK_MIN_SIGNAL = 0.05
_FILE_EXT_TERMS = frozenset({"pdf", "docx", "txt", "md", "markdown", "doc"})


@dataclass
class RetrievalParams:
    dense_top_k: int = 20
    sparse_top_k: int = 20
    rrf_k: int = 60
    rerank_top_n: int = 20
    final_top_k: int = 6


@dataclass
class RetrievalResult:
    passages: list[Passage]
    candidates: int = 0  # size of the pool before reranking/cutting
    dropped_obsolete: int = 0  # vector hits ignored because their chunk is not in an active version
    timings_ms: dict[str, float] = field(default_factory=dict)
    mode: str = "dense"
    reranked: bool = False
    rerank_skipped: bool = False  # the reranker ran but found nothing it considers relevant, so the hybrid order was kept
    named_documents: list[str] = field(default_factory=list)  # documents the question refers to by (part of) their file name


def rrf_fuse(lists: dict[str, list[str]], k: int = 60) -> list[tuple[str, float, dict[str, int]]]:
    """Reciprocal rank fusion. `lists` maps a source name to its ranked ids (best first). Returns (id, score, ranks) best first."""
    score: dict[str, float] = {}
    ranks: dict[str, dict[str, int]] = {}
    for name, ids in lists.items():
        for r, i in enumerate(ids, start=1):
            score[i] = score.get(i, 0.0) + 1.0 / (k + r)
            ranks.setdefault(i, {})[name] = r
    order = sorted(score, key=lambda i: (-score[i], min(ranks[i].values()), i))
    return [(i, score[i], ranks[i]) for i in order]


class Retriever:
    def __init__(self, db: Database, embedder: Embedder, store: VectorStore, reranker: Reranker | None, params: RetrievalParams):
        self.db, self.embedder, self.store, self.reranker, self.params = db, embedder, store, reranker, params

    def _passages(self, ids: Sequence[str]) -> tuple[dict[str, Passage], int]:
        rows = self.db.get_passages(ids)
        out = {cid: Passage(chunk_id=cid, document_id=r["document_id"], document_name=r["document_name"], version=r["version"], idx=r["idx"],
                            page=r["page"], heading=r["heading"], text=r["text"], doc_date=r["doc_date"]) for cid, r in rows.items()}
        return out, len(set(ids)) - len(out)

    def _name_matches(self, query: str, document_ids: Sequence[str] | None, limit: int = 4) -> list[str]:
        """Documents whose file name the question mentions ("class 12", "2026 resume"): at least two shared content words (one if
        the name has only one). File names are not part of the passage text, so neither search can find them."""
        q = {t for t in content_terms(query) if t not in _FILE_EXT_TERMS}
        scored: list[tuple[int, str]] = []
        for d in self.db.active_documents(list(document_ids) if document_ids is not None else None):
            name_terms = {t for t in content_terms(re.sub(r"[_\-.]+", " ", d["name"])) if t not in _FILE_EXT_TERMS}
            shared = len(q & name_terms)
            if name_terms and shared >= min(2, len(name_terms)):
                scored.append((shared, d["id"]))
        scored.sort(key=lambda x: (-x[0], x[1]))
        return [i for _, i in scored[:limit]]

    def retrieve(self, query: str, *, mode: str = "hybrid", rerank: bool = False, document_ids: Sequence[str] | None = None,
                 final_k: int | None = None) -> RetrievalResult:
        p = self.params
        query = expand_abbreviations(query)  # "sem 1" -> "semester 1"
        final_k = final_k or p.final_top_k
        timings: dict[str, float] = {}
        res = RetrievalResult(passages=[], mode=mode)
        if document_ids is not None and len(document_ids) == 0:
            return res

        t = time.perf_counter()
        dense_hits = self.store.query(self.embedder.embed_query(query), p.dense_top_k, list(document_ids) if document_ids is not None else None)
        timings["dense"] = (time.perf_counter() - t) * 1000
        sparse_hits: list[tuple[str, float]] = []
        if mode == "hybrid":
            t = time.perf_counter()
            sparse_hits = self.db.sparse_search(query, p.sparse_top_k, document_ids)
            timings["sparse"] = (time.perf_counter() - t) * 1000

        name_ids: list[str] = []
        if mode == "hybrid":  # chunks of documents named in the question, interleaved so each named document gets a turn
            named = self._name_matches(query, document_ids)
            res.named_documents = named
            per_doc = self.db.document_chunk_ids(named, per_doc=3)
            name_ids = [ids[r] for r in range(3) for d in named if r < len(ids := per_doc.get(d, []))]
        all_ids = list(dict.fromkeys([i for i, _ in dense_hits] + [i for i, _ in sparse_hits] + name_ids))
        passages, dropped = self._passages(all_ids)
        res.dropped_obsolete = dropped
        dense_live = [(i, s) for i, s in dense_hits if i in passages]
        sparse_live = [(i, s) for i, s in sparse_hits if i in passages]
        for r, (i, s) in enumerate(dense_live, start=1):
            passages[i].scores["dense"], passages[i].ranks["dense"] = s, r
        for r, (i, s) in enumerate(sparse_live, start=1):
            passages[i].scores["sparse"], passages[i].ranks["sparse"] = s, r

        t = time.perf_counter()
        if mode == "hybrid":
            lists = {"dense": [i for i, _ in dense_live], "sparse": [i for i, _ in sparse_live]}
            if name_ids:
                lists["name"] = [i for i in name_ids if i in passages]
            fused = rrf_fuse(lists, p.rrf_k)
            ordered = []
            for i, sc, _rank in fused:
                passages[i].scores["rrf"] = sc
                ordered.append(passages[i])
        else:
            ordered = [passages[i] for i, _ in dense_live]
        timings["fuse"] = (time.perf_counter() - t) * 1000
        res.candidates = len(ordered)

        if rerank and self.reranker is not None and ordered:
            pool = ordered[: p.rerank_top_n]
            t = time.perf_counter()
            scores = self.reranker.score(query, [x.text for x in pool])
            timings["rerank"] = (time.perf_counter() - t) * 1000
            for x, s in zip(pool, scores):
                x.scores["rerank"] = s
            if max(scores) >= RERANK_MIN_SIGNAL:
                pool.sort(key=lambda x: -x.scores["rerank"])  # stable: ties keep the fused order
                ordered = pool
                res.reranked = True
            else:
                res.rerank_skipped = True

        res.passages = ordered[:final_k]
        res.timings_ms = {k: round(v, 3) for k, v in timings.items()}
        return res
