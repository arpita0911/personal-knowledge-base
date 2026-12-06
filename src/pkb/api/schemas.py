"""Request models for the HTTP API (responses are plain JSON documented in docs/api.md)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class CollectionIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)


class DocumentPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    collection_id: str | None = None
    clear_collection: bool = False
    tags: list[str] | None = None
    doc_date: str | None = Field(default=None, max_length=32)


class QueryIn(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    arm: Literal["A0", "A1", "A2", "A3"] | None = None
    document_ids: list[str] | None = None
    collection_ids: list[str] | None = None
    final_k: int | None = Field(default=None, ge=1, le=20)
