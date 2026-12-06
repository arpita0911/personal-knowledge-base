"""Evidence assessment (arm A3): decide from retrieval signals whether the retrieved passages are likely to suffice.

Features (all computed from the question and the retrieved passages):
  relevance  - score of the best passage (reranker probability; falls back to dense cosine, then normalised RRF)
  coverage   - share of the question's content terms found in the top passages (lexical, stemmed)
  margin     - best minus second-best relevance (reported, not thresholded)

Verdict: `insufficient` if relevance < t_low or coverage < c_low; `sufficient` if relevance >= t_high and coverage >= c_high;
otherwise `weak` (answer, but the prompt asks the model to state what is not covered).

Thresholds are NOT hand-picked: `calibrate()` fits them on the labelled dev split (see evaluation/calibrate.py). Without a
calibration file, conservative defaults are used and every response says so.

Uncalibrated, the relevance score is only informative: cross-encoder probabilities are not on a fixed scale (a model trained on web
search can score every passage of a grade card or a resume near zero), so with the default thresholds only the lexical coverage
test may refuse a question outright; low relevance just downgrades the verdict to `weak` (the model is then told the evidence may
be incomplete). Calibrated thresholds apply in full."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from pkb.models import Passage
from pkb.textutil import _META_STEMS, content_terms, expand_abbreviations, stem

ASSESSOR_VERSION = "assess-v2"
COVERAGE_PASSAGES = 3

# Words that describe the TASK ("summarise", "compare", "my newest document") rather than content that has to be found in a
# passage. They must not count against coverage, or every meta-question looks unsupported. Kept deliberately short: words such as
# "much" or "many" DO carry information for the refusal calibration.
_TASK_WORDS = frozenset("""summarise summarize summary overview compare comparison newest latest oldest recent main point points""".split())
_IGNORED_STEMS = _META_STEMS | {stem(w) for w in _TASK_WORDS}


@dataclass
class Thresholds:
    t_low: float = 0.10
    t_high: float = 0.50
    c_low: float = 0.25
    c_high: float = 0.50
    calibrated: bool = False
    info: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def load(cls, path: Path | None, *, reranker: str | None = None, embedder: str | None = None) -> "Thresholds":
        """Calibrated thresholds from `calibration.json`, if present and made with the same models; otherwise defaults."""
        if path is None or not Path(path).is_file():
            return cls()
        try:
            raw = json.loads(Path(path).read_text(encoding="utf-8"))
            t = cls(**{k: raw[k] for k in ("t_low", "t_high", "c_low", "c_high")}, calibrated=True, info=raw.get("info", {}))
        except (OSError, ValueError, KeyError, TypeError):
            return cls()
        info = t.info
        if (reranker and info.get("reranker") not in (None, reranker)) or (embedder and info.get("embedder") not in (None, embedder)):
            return cls(info={"ignored_calibration": "made with different models"})
        return t

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({**{k: getattr(self, k) for k in ("t_low", "t_high", "c_low", "c_high")}, "info": self.info}, indent=2), encoding="utf-8")


@dataclass
class Assessment:
    verdict: str  # sufficient | weak | insufficient
    relevance: float
    coverage: float
    margin: float
    reasons: list[str]
    thresholds: dict[str, Any]
    calibrated: bool
    version: str = ASSESSOR_VERSION

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def passage_relevance(p: Passage, *, rrf_k: int = 60) -> float:
    if "rerank" in p.scores:
        return float(p.scores["rerank"])
    if "dense" in p.scores:
        return max(0.0, float(p.scores["dense"]))
    if "rrf" in p.scores:
        return min(1.0, float(p.scores["rrf"]) * (rrf_k + 1) / 2)
    return 0.0


def term_coverage(question: str, passages: list[Passage], n: int = COVERAGE_PASSAGES) -> float:
    q = {t for t in content_terms(expand_abbreviations(question)) if t not in _IGNORED_STEMS}
    if not q:
        return 1.0
    have: set[str] = set()
    for p in passages[:n]:
        have |= set(content_terms(p.text)) | set(content_terms(p.heading))
    return len(q & have) / len(q)


def features(question: str, passages: list[Passage]) -> dict[str, float]:
    rel = sorted((passage_relevance(p) for p in passages), reverse=True)  # best passage, whatever its position in the list
    return {"relevance": rel[0] if rel else 0.0, "coverage": term_coverage(question, passages) if passages else 0.0,
            "margin": (rel[0] - rel[1]) if len(rel) > 1 else (rel[0] if rel else 0.0)}


def assess(question: str, passages: list[Passage], th: Thresholds) -> Assessment:
    f = features(question, passages)
    reasons: list[str] = []
    if not passages:
        verdict, reasons = "insufficient", ["no passages were retrieved"]
    else:
        low_relevance = f["relevance"] < th.t_low
        if low_relevance and th.calibrated:
            reasons.append(f"best passage relevance {f['relevance']:.2f} is below {th.t_low:.2f}")
        if f["coverage"] < th.c_low:
            reasons.append(f"only {f['coverage']:.0%} of the question's terms appear in the top passages (minimum {th.c_low:.0%})")
        if reasons:
            verdict = "insufficient"
        elif f["relevance"] >= th.t_high and f["coverage"] >= th.c_high:
            verdict = "sufficient"
        else:
            verdict = "weak"
            reasons.append("low relevance score (not calibrated, so not used to refuse)" if low_relevance else
                           "evidence is present but below the level of well-supported questions")
    return Assessment(verdict=verdict, relevance=round(f["relevance"], 4), coverage=round(f["coverage"], 4), margin=round(f["margin"], 4),
                      reasons=reasons, thresholds={k: getattr(th, k) for k in ("t_low", "t_high", "c_low", "c_high")}, calibrated=th.calibrated)
