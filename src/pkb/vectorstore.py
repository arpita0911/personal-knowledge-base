"""Vector store interface with an in-memory implementation (tests, tiny libraries) and ChromaDB (persistent, default).

SQLite is the source of truth for which chunks exist; the vector store only holds embeddings keyed by chunk id plus
{document_id, version} metadata. Retrieval re-checks every hit against SQLite, so a stale vector can never surface."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Protocol, Sequence

import numpy as np

from pkb.errors import VectorStoreError


class VectorStore(Protocol):
    def upsert(self, ids: Sequence[str], embeddings: np.ndarray, metadatas: Sequence[dict]) -> None: ...

    def delete(self, ids: Sequence[str]) -> None: ...

    def delete_document(self, document_id: str) -> None: ...

    def query(self, embedding: np.ndarray, k: int, document_ids: Sequence[str] | None = None) -> list[tuple[str, float]]: ...

    def ids_for_document(self, document_id: str) -> list[str]: ...

    def all_ids(self) -> list[str]: ...

    def count(self) -> int: ...

    def reset(self) -> None: ...


class InMemoryVectorStore:
    """Brute-force cosine search over normalised vectors."""

    def __init__(self) -> None:
        self._data: dict[str, tuple[np.ndarray, dict]] = {}

    def upsert(self, ids, embeddings, metadatas) -> None:
        for i, e, m in zip(ids, embeddings, metadatas):
            self._data[i] = (np.asarray(e, dtype=np.float32), dict(m))

    def delete(self, ids) -> None:
        for i in ids:
            self._data.pop(i, None)

    def delete_document(self, document_id: str) -> None:
        for i in [i for i, (_, m) in self._data.items() if m.get("document_id") == document_id]:
            del self._data[i]

    def query(self, embedding, k, document_ids=None):
        allowed = set(document_ids) if document_ids is not None else None
        items = [(i, v) for i, (v, m) in self._data.items() if allowed is None or m.get("document_id") in allowed]
        if not items:
            return []
        mat = np.stack([v for _, v in items])
        q = np.asarray(embedding, dtype=np.float32)
        sims = mat @ q / (np.linalg.norm(mat, axis=1) * (np.linalg.norm(q) or 1.0) + 1e-12)
        order = np.argsort(-sims, kind="stable")[:k]
        return [(items[j][0], float(sims[j])) for j in order]

    def ids_for_document(self, document_id: str) -> list[str]:
        return sorted(i for i, (_, m) in self._data.items() if m.get("document_id") == document_id)

    def all_ids(self) -> list[str]:
        return sorted(self._data)

    def count(self) -> int:
        return len(self._data)

    def reset(self) -> None:
        self._data.clear()


class ChromaVectorStore:
    """ChromaDB persistent collection (cosine). One collection per embedding fingerprint, so changing the embedding
    model never mixes vector spaces. Imported lazily."""

    BATCH = 2000

    def __init__(self, path: Path, fingerprint: str):
        self.path = Path(path)
        safe = re.sub(r"[^A-Za-z0-9]+", "_", fingerprint).strip("_")[:36]
        self.collection_name = f"pkb_{safe}_{hashlib.sha1(fingerprint.encode()).hexdigest()[:8]}"
        self._col = None

    def _collection(self):
        if self._col is None:
            try:
                import chromadb
            except ImportError as exc:
                raise VectorStoreError("chromadb is not installed. Install requirements.txt.") from exc
            try:
                self.path.mkdir(parents=True, exist_ok=True)
                client = chromadb.PersistentClient(path=str(self.path))
                self._client = client
                self._col = client.get_or_create_collection(self.collection_name, metadata={"hnsw:space": "cosine"})
            except Exception as exc:
                raise VectorStoreError(f"Could not open the vector store at {self.path}: {exc}") from exc
        return self._col

    def _guard(self, fn, *a, **k):
        try:
            return fn(*a, **k)
        except VectorStoreError:
            raise
        except Exception as exc:
            raise VectorStoreError(f"Vector store error: {exc}") from exc

    def upsert(self, ids, embeddings, metadatas) -> None:
        col, ids = self._collection(), list(ids)
        for i in range(0, len(ids), self.BATCH):
            j = i + self.BATCH
            self._guard(col.upsert, ids=ids[i:j], embeddings=[np.asarray(e, dtype=np.float32).tolist() for e in embeddings[i:j]],
                        metadatas=[dict(m) for m in metadatas[i:j]])

    def delete(self, ids) -> None:
        col, ids = self._collection(), list(ids)
        for i in range(0, len(ids), self.BATCH):
            self._guard(col.delete, ids=ids[i:i + self.BATCH])

    def delete_document(self, document_id: str) -> None:
        self._guard(self._collection().delete, where={"document_id": document_id})

    def query(self, embedding, k, document_ids=None):
        col = self._collection()
        n = self._guard(col.count)
        if n == 0 or k <= 0:
            return []
        where = None
        if document_ids is not None:
            if not document_ids:
                return []
            where = {"document_id": {"$in": list(document_ids)}}
        res = self._guard(col.query, query_embeddings=[np.asarray(embedding, dtype=np.float32).tolist()], n_results=min(k, n), where=where)
        ids, dists = (res.get("ids") or [[]])[0], (res.get("distances") or [[]])[0]
        return [(i, 1.0 - float(d)) for i, d in zip(ids, dists)]

    def ids_for_document(self, document_id: str) -> list[str]:
        return sorted(self._guard(self._collection().get, where={"document_id": document_id}, include=[]).get("ids", []))

    def all_ids(self) -> list[str]:
        return sorted(self._guard(self._collection().get, include=[]).get("ids", []))

    def count(self) -> int:
        return int(self._guard(self._collection().count))

    def reset(self) -> None:
        self._collection()
        self._guard(self._client.delete_collection, self.collection_name)
        self._col = None


def build_vector_store(settings, fingerprint: str) -> VectorStore:
    if settings.vector_backend == "memory":
        return InMemoryVectorStore()
    return ChromaVectorStore(settings.chroma_dir, fingerprint)
