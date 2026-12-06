"""Composition root: builds the object graph from Settings. Tests inject fakes for the LLM, embedder, vector store and reranker."""

from __future__ import annotations

import importlib.util
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pkb.assessment import Thresholds
from pkb.config import Settings
from pkb.db import Database
from pkb.embeddings import Embedder, build_embedder
from pkb.ingestion.chunking import ChunkParams
from pkb.ingestion.manager import IngestionManager
from pkb.ingestion.pipeline import IngestionService
from pkb.llm import LLM, OllamaClient
from pkb.qa import QAService
from pkb.rerank import Reranker, build_reranker
from pkb.retrieval import Retriever, RetrievalParams
from pkb.vectorstore import VectorStore, build_vector_store


@dataclass
class Services:
    settings: Settings
    db: Database
    embedder: Embedder
    store: VectorStore
    reranker: Reranker | None
    llm: LLM
    retriever: Retriever
    ingestion: IngestionService
    manager: IngestionManager
    qa: QAService
    calibration_path: Path | None = None  # where calibrated evidence thresholds live (the evaluation library shares the main one)

    def thresholds(self) -> Thresholds:
        return Thresholds.load(self.calibration_path or self.settings.calibration_path, reranker=self.reranker.name if self.reranker else None,
                               embedder=self.embedder.fingerprint)

    def health(self) -> dict[str, Any]:
        s = self.settings
        present = lambda mod: importlib.util.find_spec(mod) is not None  # noqa: E731
        th = self.thresholds()
        return {
            "ollama": self.llm.health(),
            "llm_model": s.llm_model,
            "embedding": {"backend": s.embedding_backend, "model": s.embedding_model, "library_installed": present("sentence_transformers") or s.embedding_backend == "hashing"},
            "reranker": {"backend": s.reranker_backend, "model": s.reranker_model if s.reranker_backend != "none" else None},
            "vector_store": {"backend": s.vector_backend, "library_installed": present("chromadb") or s.vector_backend == "memory"},
            "library": self.db.stats(),
            "calibration": {"calibrated": th.calibrated, "info": th.info},
            "default_arm": s.arm,
        }

    def public_settings(self) -> dict[str, Any]:
        s = self.settings
        return {
            "llm_model": s.llm_model, "embedding_model": s.embedding_model, "embedding_backend": s.embedding_backend,
            "reranker_model": s.reranker_model, "reranker_backend": s.reranker_backend, "vector_backend": s.vector_backend,
            "chunk_chars": s.chunk_chars, "chunk_overlap_chars": s.chunk_overlap_chars, "dense_top_k": s.dense_top_k,
            "sparse_top_k": s.sparse_top_k, "rrf_k": s.rrf_k, "rerank_top_n": s.rerank_top_n, "final_top_k": s.final_top_k,
            "support_min": s.support_min, "default_arm": s.arm, "max_upload_mb": s.max_upload_mb,
            "arms": {"A0": "Dense retrieval", "A1": "Hybrid retrieval", "A2": "Hybrid + reranking", "A3": "Hybrid + reranking + evidence checks"},
            "fingerprint": self.ingestion.fingerprint,
        }

    def close(self) -> None:
        self.manager.shutdown(wait=False)
        self.db.close()


def build_services(settings: Settings, *, llm: LLM | None = None, embedder: Embedder | None = None, store: VectorStore | None = None,
                   reranker: Reranker | None | str = "auto", db: Database | None = None, start_worker: bool = True,
                   calibration_path: Path | None = None) -> Services:
    db = db or Database(settings.db_path)
    embedder = embedder or build_embedder(settings)
    store = store or build_vector_store(settings, embedder.fingerprint)
    rr = build_reranker(settings) if reranker == "auto" else reranker
    llm = llm or OllamaClient.from_settings(settings)
    retriever = Retriever(db, embedder, store, rr, RetrievalParams(settings.dense_top_k, settings.sparse_top_k, settings.rrf_k,
                                                                     settings.rerank_top_n, settings.final_top_k))
    ingestion = IngestionService(db, embedder, store, settings.files_dir,
                                 ChunkParams(settings.chunk_chars, settings.chunk_overlap_chars, settings.min_chunk_chars),
                                 max_upload_bytes=settings.max_upload_mb * 1024 * 1024, processing_params=settings.processing_params())
    manager = IngestionManager(ingestion)
    svc = Services(settings=settings, db=db, embedder=embedder, store=store, reranker=rr, llm=llm, retriever=retriever, ingestion=ingestion,
                   manager=manager, qa=None, calibration_path=calibration_path)  # type: ignore[arg-type]
    models = {"llm": settings.llm_model, "embedder": embedder.fingerprint, "reranker": rr.name if rr else None}
    svc.qa = QAService(db, retriever, llm, final_k=settings.final_top_k, support_min=settings.support_min, thresholds=svc.thresholds, models=models)
    if start_worker:
        manager.start()
    return svc
