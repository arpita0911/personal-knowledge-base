"""Retrieval: dense (vector store), sparse (SQLite FTS5 BM25), hybrid (reciprocal rank fusion) and optional reranking.

Every candidate is hydrated from SQLite, which only returns chunks of ACTIVE document versions: stale vectors are ignored."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Sequence

from pkb.db import Database
from pkb.embeddings import Embedder
from pkb.models import Passage
from pkb.rerank import Reranker
from pkb.textutil import expand_abbreviations
from pkb.vectorstore import VectorStore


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

        all_ids = list(dict.fromkeys([i for i, _ in dense_hits] + [i for i, _ in sparse_hits]))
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
            fused = rrf_fuse({"dense": [i for i, _ in dense_live], "sparse": [i for i, _ in sparse_live]}, p.rrf_k)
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
            pool.sort(key=lambda x: -x.scores["rerank"])  # stable: ties keep the fused order
            ordered = pool
            res.reranked = True

        res.passages = ordered[:final_k]
        res.timings_ms = {k: round(v, 3) for k, v in timings.items()}
        return res
