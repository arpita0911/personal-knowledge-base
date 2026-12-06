"""Benchmark schema, loader and offline validation.

Labels are independent of the system under test: gold spans are VERBATIM quotes from the corpus documents (not chunk ids), so
they stay valid when chunking or embedding settings change. `validate_benchmark` proves every quote really occurs in the text
the system will extract (and on the stated PDF page)."""

from __future__ import annotations

import hashlib
from collections import Counter
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, ValidationError, model_validator

from pkb.errors import ConfigError
from pkb.textutil import normalize_for_match

CATEGORIES = ["single_fact", "terminology", "multi_section", "cross_document", "comparison", "unanswerable", "conflict"]


class Span(BaseModel):
    doc: str  # corpus file name, e.g. "ml_optimization.md"
    quote: str
    page: int | None = None


class Conflict(BaseModel):
    docs: list[str]  # the documents that disagree
    values: list[str]  # the competing values (each must appear in the answer for the conflict to count as surfaced)
    newer: str | None = None


class Question(BaseModel):
    id: str
    category: Literal["single_fact", "terminology", "multi_section", "cross_document", "comparison", "unanswerable", "conflict"]
    split: Literal["dev", "test"] = "test"
    question: str
    answerable: bool = True
    reference_answer: str
    keypoints: list[list[str]] = Field(default_factory=list)  # every inner list = alternatives; all keypoints must be present
    spans: list[Span] = Field(default_factory=list)
    conflict: Conflict | None = None

    @model_validator(mode="after")
    def _check(self) -> "Question":
        if self.answerable and not (self.keypoints and self.spans):
            raise ValueError(f"{self.id}: answerable questions need keypoints and spans")
        if not self.answerable and (self.keypoints or self.spans or self.conflict):
            raise ValueError(f"{self.id}: unanswerable questions have no keypoints, spans or conflict")
        if (self.category == "unanswerable") == self.answerable:
            raise ValueError(f"{self.id}: category 'unanswerable' must match answerable=false")
        if (self.category == "conflict") != (self.conflict is not None):
            raise ValueError(f"{self.id}: conflict questions (only) carry a conflict block")
        if self.conflict and (len(self.conflict.docs) < 2 or len(self.conflict.values) < 2):
            raise ValueError(f"{self.id}: a conflict needs at least two documents and two values")
        return self


class Benchmark(BaseModel):
    version: int = 1
    questions: list[Question]

    def select(self, split: str = "all", only: str | None = None) -> list[Question]:
        qs = [q for q in self.questions if split == "all" or q.split == split]
        if only:
            wanted = {s.strip() for s in only.split(",")}
            qs = [q for q in qs if q.id in wanted]
        return qs


def load_benchmark(path: Path) -> Benchmark:
    try:
        bm = Benchmark(**yaml.safe_load(path.read_text(encoding="utf-8")))
    except (OSError, yaml.YAMLError, ValidationError, TypeError) as exc:
        raise ConfigError(f"invalid benchmark file {path}: {exc}") from exc
    ids = [q.id for q in bm.questions]
    if len(set(ids)) != len(ids):
        raise ConfigError("duplicate question ids in the benchmark")
    return bm


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_benchmark(bm: Benchmark, docs: dict[str, list[tuple[int | None, str]]]) -> list[str]:
    """`docs` maps a corpus file name to its extracted (page, text) sections. Returns a list of problems (empty = valid)."""
    problems: list[str] = []
    norm = {name: [(pg, normalize_for_match(t)) for pg, t in secs] for name, secs in docs.items()}
    for q in bm.questions:
        for s in q.spans:
            if s.doc not in norm:
                problems.append(f"{q.id}: unknown document {s.doc!r}")
                continue
            quote = normalize_for_match(s.quote)
            if len(quote.split()) < 4:
                problems.append(f"{q.id}: quote too short to be distinctive: {s.quote!r}")
            hits = [pg for pg, t in norm[s.doc] if quote in t]
            if not hits:
                problems.append(f"{q.id}: quote not found verbatim in {s.doc}: {s.quote!r}")
            elif s.page is not None and s.page not in hits:
                problems.append(f"{q.id}: quote found in {s.doc} but not on page {s.page} (found on {hits})")
        if q.conflict:
            span_docs = {s.doc for s in q.spans}
            for d in q.conflict.docs:
                if d not in span_docs:
                    problems.append(f"{q.id}: conflicting document {d} has no gold span")
        for group in q.keypoints:
            if not group or any(not a.strip() for a in group):
                problems.append(f"{q.id}: empty keypoint alternative")
    return problems


def category_counts(bm: Benchmark) -> dict[str, int]:
    c = Counter(q.category for q in bm.questions)
    return {k: c.get(k, 0) for k in CATEGORIES}
