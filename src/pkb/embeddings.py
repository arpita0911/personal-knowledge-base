"""Embedding models behind a small interface. Sentence Transformers is imported lazily (it pulls in PyTorch); a deterministic
feature-hashing embedder is provided for tests and as a very low-resource fallback (lexical, not semantic)."""

from __future__ import annotations

import hashlib
import math
from typing import Protocol

import numpy as np

from pkb.errors import EmbeddingError
from pkb.textutil import content_terms


class Embedder(Protocol):
    fingerprint: str  # identifies model + settings; part of the document processing fingerprint

    @property
    def dim(self) -> int: ...

    def embed_documents(self, texts: list[str]) -> np.ndarray: ...

    def embed_query(self, text: str) -> np.ndarray: ...


def _normalise(m: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(m, axis=-1, keepdims=True)
    return (m / np.where(norms == 0, 1.0, norms)).astype(np.float32)


class SentenceTransformerEmbedder:
    def __init__(self, model: str, *, device: str = "auto", batch_size: int = 32, query_prefix: str = ""):
        self.model_name, self.device_pref, self.batch_size, self.query_prefix = model, device, batch_size, query_prefix
        self.fingerprint = f"st:{model}"
        self._model = None

    def _ensure(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer

                device = self.device_pref
                if device == "auto":
                    import torch

                    device = "cuda" if torch.cuda.is_available() else "cpu"
                self._model = SentenceTransformer(self.model_name, device=device)
            except ImportError as exc:
                raise EmbeddingError("sentence-transformers is not installed. Install requirements.txt.") from exc
            except Exception as exc:
                raise EmbeddingError(f"Could not load the embedding model '{self.model_name}': {exc}") from exc
        return self._model

    @property
    def dim(self) -> int:
        return int(self._ensure().get_sentence_embedding_dimension())

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        try:
            vecs = self._ensure().encode(texts, batch_size=self.batch_size, normalize_embeddings=True, show_progress_bar=False)
        except EmbeddingError:
            raise
        except Exception as exc:
            raise EmbeddingError(f"Embedding failed: {exc}") from exc
        return np.asarray(vecs, dtype=np.float32)

    def embed_query(self, text: str) -> np.ndarray:
        return self.embed_documents([self.query_prefix + text])[0]


class HashingEmbedder:
    """Deterministic bag-of-stems feature hashing (unigrams + bigrams), L2-normalised. Stable across runs and machines."""

    def __init__(self, dim: int = 256):
        self._dim = dim
        self.fingerprint = f"hashing:{dim}"

    @property
    def dim(self) -> int:
        return self._dim

    def _vec(self, text: str) -> np.ndarray:
        v = np.zeros(self._dim, dtype=np.float32)
        terms = content_terms(text)
        feats = terms + [f"{a}_{b}" for a, b in zip(terms, terms[1:])]
        for f in feats:
            h = int.from_bytes(hashlib.md5(f.encode("utf-8")).digest()[:8], "little")
            v[h % self._dim] += 1.0 if (h >> 63) & 1 == 0 else -1.0
        return v

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self._dim), dtype=np.float32)
        return _normalise(np.stack([self._vec(t) for t in texts]))

    def embed_query(self, text: str) -> np.ndarray:
        return self.embed_documents([text])[0]


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    d = float(np.linalg.norm(a) * np.linalg.norm(b))
    return 0.0 if d == 0 or math.isnan(d) else float(np.dot(a, b) / d)


def build_embedder(settings) -> Embedder:
    if settings.embedding_backend == "hashing":
        return HashingEmbedder()
    return SentenceTransformerEmbedder(settings.embedding_model, device=settings.embedding_device,
                                       batch_size=settings.embedding_batch_size, query_prefix=settings.embedding_query_prefix)
