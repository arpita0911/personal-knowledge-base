"""Plain data containers shared across the ingestion, retrieval and answering pipelines."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Section:
    """A contiguous piece of extracted text: one PDF page, or one heading section of a text/DOCX document."""
    text: str
    page: int | None = None  # 1-based; None for formats without reliable pages (TXT, MD, DOCX)
    heading: str = ""
    index: int = 0


@dataclass
class ExtractedDocument:
    sections: list[Section]
    page_count: int | None = None
    title: str = ""


@dataclass
class ChunkDraft:
    idx: int
    text: str
    page_start: int | None
    page_end: int | None
    heading: str
    section_idx: int
    char_start: int  # offsets inside the section text (after cleaning)
    char_end: int


@dataclass
class Passage:
    """A stored chunk returned by retrieval, with its provenance and scores."""
    chunk_id: str
    document_id: str
    document_name: str
    version: int
    idx: int
    page: int | None
    heading: str
    text: str
    doc_date: str | None = None
    scores: dict[str, float] = field(default_factory=dict)  # dense, sparse, rrf, rerank
    ranks: dict[str, int] = field(default_factory=dict)

    @property
    def score(self) -> float:
        """The score that decided the final order (rerank > rrf > dense > sparse)."""
        for k in ("rerank", "rrf", "dense", "sparse"):
            if k in self.scores:
                return self.scores[k]
        return 0.0

    def to_dict(self, *, include_text: bool = True) -> dict[str, Any]:
        d = asdict(self)
        if not include_text:
            d.pop("text")
        return d


@dataclass
class Citation:
    """A displayed citation. Every field comes from stored metadata, never from model output."""
    n: int
    chunk_id: str
    document_id: str
    document_name: str
    version: int
    page: int | None
    heading: str
    excerpt: str  # the stored chunk text
    highlight: str  # the sentence of the chunk that best matches the cited statement(s)
    sentences: list[int] = field(default_factory=list)  # indexes of answer sentences it supports
    doc_date: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
