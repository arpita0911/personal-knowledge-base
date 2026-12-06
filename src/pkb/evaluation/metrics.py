"""Metrics for the RAG ablation. Pure Python/numpy-free, so they are exhaustively unit-tested.

Retrieval relevance is defined on gold SPANS (verbatim quotes), not chunk ids: a retrieved chunk "covers" a span if it contains the
quote (after whitespace/case normalisation) or at least COVER_MIN of the quote's tokens, so results stay comparable across chunking
configurations.

Generation metrics are deterministic proxies and are reported with their definitions in docs/evaluation.md:
  correctness        every keypoint group (alternatives joined by OR) occurs in the answer text
  faithfulness       share of claim-like answer sentences supported by the UNION of the retrieved passages (token containment >= FAITH_MIN,
                     numbers must occur). Deliberately a different measure from the verifier (unstemmed tokens, all retrieved passages)
  citation precision share of displayed citations whose passage covers a gold span;  citation recall = share of gold spans cited
  citation validity  share of [S#] markers in the raw answer that pointed at a provided passage
An optional LLM judge (evaluation/judge.py) adds a supplementary faithfulness/relevance signal; it is never the sole source of truth."""

from __future__ import annotations

import math
import re
from collections import defaultdict
from typing import Any, Sequence

from pkb.evaluation.benchmark import CATEGORIES, Question, Span
from pkb.textutil import STOPWORDS, is_number, normalize_for_match, split_sentences, tokens

COVER_MIN = 0.6
FAITH_MIN = 0.6
K_LIST = (1, 3, 5, 10)
_HEDGE = re.compile(r"\b(not (?:covered|mentioned|specified|stated|provided)|no information|cannot be determined|conflict|disagree|differ)\w*", re.I)


# ---- statistics ------------------------------------------------------------------------------------------------------
def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float | None, float | None]:
    if n == 0:
        return None, None
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, centre - half), min(1.0, centre + half)


def rate(k: int, n: int) -> dict[str, Any]:
    lo, hi = wilson(k, n)
    return {"value": (k / n) if n else None, "n": n, "k": k, "lo": lo, "hi": hi}


def mean(values: Sequence[float]) -> dict[str, Any]:
    vals = [v for v in values if v is not None]
    return {"value": (sum(vals) / len(vals)) if vals else None, "n": len(vals), "lo": None, "hi": None}


def percentile(values: Sequence[float], p: float) -> float | None:
    vals = sorted(values)
    if not vals:
        return None
    pos = (len(vals) - 1) * p / 100
    lo, hi = math.floor(pos), math.ceil(pos)
    return vals[lo] + (vals[hi] - vals[lo]) * (pos - lo)


# ---- retrieval -------------------------------------------------------------------------------------------------------
def covers(chunk_text: str, quote: str) -> bool:
    c, q = normalize_for_match(chunk_text), normalize_for_match(quote)
    if q in c:
        return True
    qt = set(tokens(quote))
    return bool(qt) and len(qt & set(tokens(chunk_text))) / len(qt) >= COVER_MIN


def span_hits(passages: Sequence[dict[str, Any]], spans: Sequence[Span], docs_by_id: dict[str, str]) -> list[list[bool]]:
    """hits[i][j] = passage i covers span j (the passage must come from the span's document)."""
    return [[docs_by_id.get(p["document_id"]) == s.doc and covers(p["excerpt"], s.quote) for s in spans] for p in passages]


def retrieval_metrics(passages: Sequence[dict[str, Any]], spans: Sequence[Span], docs_by_id: dict[str, str]) -> dict[str, float]:
    """Recall@K, MRR and nDCG@10 for ONE answerable question."""
    hits = span_hits(passages, spans, docs_by_id)
    out: dict[str, float] = {}
    for k in K_LIST:
        covered = {j for row in hits[:k] for j, h in enumerate(row) if h}
        out[f"recall@{k}"] = len(covered) / len(spans)
    first = next((i for i, row in enumerate(hits, start=1) if any(row)), None)
    out["mrr"] = 1.0 / first if first else 0.0
    rel = [1.0 if any(row) else 0.0 for row in hits[:10]]
    dcg = sum(r / math.log2(i + 2) for i, r in enumerate(rel))
    ideal = sum(1.0 / math.log2(i + 2) for i in range(min(len(spans), 10)))
    out["ndcg@10"] = dcg / ideal if ideal else 0.0
    return out


# ---- generation ------------------------------------------------------------------------------------------------------
def _norm_answer(text: str) -> str:
    t = normalize_for_match(text)
    t = re.sub(r"(?<=\d),(?=\d{3}\b)", "", t)  # 1,200 -> 1200
    return t


def keypoints_present(answer: str, keypoints: Sequence[Sequence[str]]) -> bool:
    a = _norm_answer(answer)
    return bool(keypoints) and all(any(_norm_answer(alt) in a for alt in group) for group in keypoints)


def faithfulness(answer: str, passages: Sequence[dict[str, Any]]) -> tuple[int, int]:
    """(supported claim sentences, claim sentences) of an answer against the union of the retrieved passages."""
    union = set()
    for p in passages:
        union |= set(tokens(p["excerpt"]))
    claims = supported = 0
    for s in split_sentences(re.sub(r"\[\d+\](?:\[\d+\])*", "", answer)):
        terms = [t for t in tokens(s) if is_number(t) or (t not in STOPWORDS and len(t) >= 3)]
        has_number = any(is_number(t) for t in terms)
        if (len(set(terms)) < 4 and not has_number) or (_HEDGE.search(s) and not has_number and len(set(terms)) <= 8):
            continue
        claims += 1
        uniq = set(terms)
        if not any(is_number(t) and t not in union for t in uniq) and len(uniq & union) / len(uniq) >= FAITH_MIN:
            supported += 1
    return supported, claims


def citation_quality(citations: Sequence[dict[str, Any]], spans: Sequence[Span], docs_by_id: dict[str, str]) -> tuple[int, int, int, int]:
    """(relevant citations, citations, covered spans, spans)."""
    rel = 0
    covered: set[int] = set()
    for c in citations:
        hit = False
        for j, s in enumerate(spans):
            if docs_by_id.get(c["document_id"]) == s.doc and covers(c["excerpt"], s.quote):
                hit = True
                covered.add(j)
        rel += hit
    return rel, len(citations), len(covered), len(spans)


# ---- per-question scoring ---------------------------------------------------------------------------------------------
def score_question(q: Question, result: dict[str, Any], retrieval: dict[str, float] | None, docs_by_id: dict[str, str]) -> dict[str, Any]:
    """One scored record from a QA result (`QAService.answer` output) for one benchmark question."""
    status = result["status"]
    abstained = status == "insufficient"
    errored = status == "error"
    text = " ".join(x for x in (result.get("answer", ""), result.get("conflict_note") or "") if x)
    rec: dict[str, Any] = {
        "qid": q.id, "category": q.category, "split": q.split, "answerable": q.answerable, "status": status, "abstained": abstained,
        "errored": errored, "answer": result.get("answer", ""), "timings_ms": result.get("timings_ms", {}),
        "assessment": (result.get("assessment") or {}).get("verdict"),
    }
    ver = result.get("verification") or {}
    rec["markers"], rec["invalid_markers"] = ver.get("markers", 0), ver.get("invalid_markers", 0)
    rec["answer_modified"] = bool(ver.get("removed")) and bool(ver.get("enforced"))
    if q.answerable and retrieval:
        rec.update(retrieval)
    if not q.answerable:
        rec["correct"] = abstained  # the right behaviour for an unanswerable question is to say so
        rec["hallucinated"] = (not abstained) and (not errored)
    else:
        rec["correct"] = (not abstained) and (not errored) and keypoints_present(text, q.keypoints)
        sup, cl = faithfulness(result.get("answer", ""), result.get("retrieved", []))
        rec["claims"], rec["supported_claims"] = cl, sup
        rel, ncit, cov, nspan = citation_quality(result.get("citations", []), q.spans, docs_by_id)
        rec.update({"cit_relevant": rel, "cit_total": ncit, "spans_cited": cov, "spans_total": nspan})
        rec["keypoints_in_text"] = keypoints_present(text, q.keypoints)
    if q.conflict:
        values_ok = keypoints_present(text, [[v] for v in q.conflict.values])
        cited_docs = {docs_by_id.get(c["document_id"]) for c in result.get("citations", [])}
        rec["conflict_surfaced"] = values_ok
        rec["conflict_handled"] = values_ok and status == "conflict" and len(cited_docs & set(q.conflict.docs)) >= 2
    return rec


# ---- aggregation ------------------------------------------------------------------------------------------------------
def aggregate(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Metrics for one arm from its per-question records (repeats are separate records)."""
    ans = [r for r in records if r["answerable"]]
    unans = [r for r in records if not r["answerable"]]
    answered = [r for r in ans if not r["abstained"] and not r["errored"]]
    abst = [r for r in records if r["abstained"]]
    m: dict[str, Any] = {}
    ret = [r for r in ans if "mrr" in r]
    for k in K_LIST:
        m[f"recall@{k}"] = mean([r[f"recall@{k}"] for r in ret])
    m["mrr"] = mean([r["mrr"] for r in ret])
    m["ndcg@10"] = mean([r["ndcg@10"] for r in ret])
    m["correctness"] = rate(sum(r["correct"] for r in ans), len(ans))
    m["correctness_overall"] = rate(sum(r["correct"] for r in records), len(records))
    claims = sum(r["claims"] for r in answered)
    m["faithfulness"] = rate(sum(r["supported_claims"] for r in answered), claims)
    m["unsupported_rate"] = rate(claims - sum(r["supported_claims"] for r in answered), claims)
    m["answers_with_unsupported"] = rate(sum(r["claims"] > r["supported_claims"] for r in answered), len(answered))
    m["citation_precision"] = rate(sum(r["cit_relevant"] for r in ans), sum(r["cit_total"] for r in ans))
    m["citation_recall"] = rate(sum(r["spans_cited"] for r in answered), sum(r["spans_total"] for r in answered))
    markers, invalid = sum(r["markers"] for r in records), sum(r["invalid_markers"] for r in records)
    m["citation_validity"] = rate(markers - invalid, markers)
    m["abstention_precision"] = rate(sum(not r["answerable"] for r in abst), len(abst))
    m["abstention_recall"] = rate(sum(r["abstained"] for r in unans), len(unans))
    m["false_abstention"] = rate(sum(r["abstained"] for r in ans), len(ans))
    m["hallucination_rate"] = rate(sum(r.get("hallucinated", False) for r in unans), len(unans))
    conf = [r for r in records if "conflict_handled" in r]
    m["conflict_handled"] = rate(sum(r["conflict_handled"] for r in conf), len(conf))
    m["conflict_surfaced"] = rate(sum(r["conflict_surfaced"] for r in conf), len(conf))
    m["answer_modified_rate"] = rate(sum(r["answer_modified"] for r in answered), len(answered))
    m["failure_rate"] = rate(sum(r["errored"] for r in records), len(records))
    for stage in ("retrieve", "generate", "total"):
        vals = [r["timings_ms"][stage] for r in records if stage in r["timings_ms"]]
        m[f"latency_{stage}_p50_ms"] = {"value": percentile(vals, 50), "n": len(vals), "lo": None, "hi": None}
        m[f"latency_{stage}_p95_ms"] = {"value": percentile(vals, 95), "n": len(vals), "lo": None, "hi": None}
    by_cat: dict[str, Any] = {}
    for cat in CATEGORIES:
        cr = [r for r in records if r["category"] == cat]
        if cr:
            by_cat[cat] = {"correctness": rate(sum(r["correct"] for r in cr), len(cr)),
                           "recall@5": mean([r["recall@5"] for r in cr if "recall@5" in r])}
    return {"metrics": m, "by_category": by_cat, "n_records": len(records)}


def reproducibility(records_by_run: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Share of questions whose status and answer are identical across repeats. Input: {"rep0|qid": record, ...}."""
    groups: dict[str, set[tuple[str, str]]] = defaultdict(set)
    counts: dict[str, int] = defaultdict(int)
    for key, rec in records_by_run.items():
        qid = key.split("|", 1)[1]
        groups[qid].add((rec["status"], rec["answer"]))
        counts[qid] += 1
    multi = [q for q, c in counts.items() if c >= 2]
    return rate(sum(len(groups[q]) == 1 for q in multi), len(multi))
