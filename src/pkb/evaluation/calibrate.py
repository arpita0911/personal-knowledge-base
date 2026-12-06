"""Fit the evidence-assessment thresholds on a labelled dev split instead of guessing them.

Label of a dev question: POSITIVE if evidence is actually sufficient, i.e. the question is answerable AND the retrieved passages
cover at least one gold span; NEGATIVE otherwise (unanswerable, or retrieval failed: abstaining is then the right call).

  (t_low, c_low): the pair that refuses the most unsupported questions (maximises TPR of "insufficient iff relevance < t_low or
                  coverage < c_low") SUBJECT TO keeping at least `min_keep` (default 90%) of the genuinely answerable ones: a QA
                  system that refuses too often is useless, so false abstention is capped explicitly. If no pair satisfies the cap
                  the best balanced accuracy is used. Thresholds are midpoints between observed values.
  (t_high, c_high): the 25th percentile of relevance / coverage among positives, so `sufficient` means "as strong as the weakest
                  quarter of genuinely answerable questions".
Calibration is only as good as the dev set; with few labelled questions the result carries a warning in `info`."""

from __future__ import annotations

import datetime as dt
import statistics
from dataclasses import dataclass
from typing import Any, Sequence

from pkb.assessment import Thresholds
from pkb.evaluation.metrics import percentile

MIN_PER_CLASS = 5


@dataclass
class DevPoint:
    qid: str
    relevance: float
    coverage: float
    positive: bool


def _candidates(values: Sequence[float]) -> list[float]:
    v = sorted(set(values))
    mids = [(a + b) / 2 for a, b in zip(v, v[1:])]
    return [0.0] + mids + [v[-1] + 1e-6] if v else [0.0]


def evaluate(points: Sequence[DevPoint], t: float, c: float) -> dict[str, float]:
    pos = [p for p in points if p.positive]
    neg = [p for p in points if not p.positive]
    flagged = lambda p: p.relevance < t or p.coverage < c  # noqa: E731 - predicted "insufficient"
    tpr = sum(flagged(p) for p in neg) / len(neg) if neg else 0.0  # unsupported questions correctly refused
    tnr = sum(not flagged(p) for p in pos) / len(pos) if pos else 0.0  # answerable questions correctly kept
    return {"tpr": tpr, "tnr": tnr, "balanced_accuracy": (tpr + tnr) / 2}


def fit_thresholds(points: Sequence[DevPoint], *, min_keep: float = 0.9, info: dict[str, Any] | None = None) -> Thresholds:
    info = dict(info or {}, min_keep=min_keep)
    pos = [p for p in points if p.positive]
    neg = [p for p in points if not p.positive]
    info.update(n_positive=len(pos), n_negative=len(neg), fitted_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
    if not pos or not neg:
        info["warning"] = "dev set lacks positives or negatives; default thresholds kept"
        return Thresholds(info=info)
    if min(len(pos), len(neg)) < MIN_PER_CLASS:
        info["warning"] = f"fewer than {MIN_PER_CLASS} dev questions in one class; treat the thresholds as rough"
    best, best_key = (0.0, 0.0), None
    for t in _candidates([p.relevance for p in points]):
        for c in _candidates([p.coverage for p in points]):
            e = evaluate(points, t, c)
            feasible = e["tnr"] >= min_keep
            key = (feasible, round(e["tpr"], 9) if feasible else round(e["balanced_accuracy"], 9), e["tnr"], -t, -c)
            if best_key is None or key > best_key:
                best, best_key = (t, c), key
    info["cap_satisfied"] = bool(best_key and best_key[0])
    t_low, c_low = best
    e = evaluate(points, t_low, c_low)
    t_high = max(t_low, percentile([p.relevance for p in pos], 25) or t_low)
    c_high = max(c_low, percentile([p.coverage for p in pos], 25) or c_low)
    info.update({k: round(v, 4) for k, v in e.items()}, median_relevance_positive=round(statistics.median(p.relevance for p in pos), 4),
                median_relevance_negative=round(statistics.median(p.relevance for p in neg), 4))
    return Thresholds(t_low=round(t_low, 4), t_high=round(t_high, 4), c_low=round(c_low, 4), c_high=round(c_high, 4), calibrated=True, info=info)
