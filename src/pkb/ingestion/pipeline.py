"""Document lifecycle: upload, update (versioned swap), delete, retry, reindex, index integrity check.

Invariants (tested):
  * A document's searchable content is exactly the chunks of its `active_version`.
  * An update indexes the NEW version completely first, then swaps (SQLite transaction: insert new chunks, delete old chunks,
    flip active_version). A failed update leaves the old version searchable.
  * Deleting a document removes SQLite chunks (and thereby FTS rows), vectors and stored files.
  * Vectors are only ever reachable through SQLite: retrieval hydrates hits from active chunks, so a stale vector is invisible
    and `check_index` can remove it."""

from __future__ import annotations

import hashlib
import json
import logging
import re
import shutil
import threading
import time
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path
from typing import Any

from pkb.db import Database, now_iso
from pkb.embeddings import Embedder
from pkb.errors import BadRequest, Busy, DuplicateDocument, ExtractionError, FileTooLarge, NotFound, PkbError
from pkb.ingestion.chunking import CHUNKER_VERSION, ChunkParams, chunk_sections
from pkb.ingestion.clean import CLEAN_VERSION
from pkb.ingestion.extractors import EXTRACTOR_VERSION, extract, file_type_for
from pkb.vectorstore import VectorStore

log = logging.getLogger(__name__)


def chunk_id(document_id: str, version: int, idx: int) -> str:
    return f"{document_id}:v{version}:{idx:04d}"


def display_name(name: str) -> str:
    """The name shown in the library: the uploaded file's own name (spaces, brackets and accents kept), minus any path and control characters."""
    base = "".join(ch for ch in Path(name.replace(chr(92), "/")).name if ch.isprintable()).strip()
    if len(base) > 200:  # keep the extension: the file type is read from it
        stem, dot, ext = base.rpartition(".")
        base = f"{stem[:199 - len(ext)]}.{ext}" if dot and 0 < len(ext) <= 8 else base[:200]
    return base or "file"


def embedding_text(document_name: str, d) -> str:
    """What the embedder sees for a chunk: the document's name and page in front of the text, so that "1st year" or "2024 resume"
    in a question can match a chunk that never repeats them (a grade-card page says "SEMESTER:1" but not which year's file it is)."""
    where = Path(document_name).stem + (f", page {d.page_start}" if d.page_start else "")
    parts = [where] + ([d.heading] if d.heading else []) + [d.text]
    return "\n".join(parts)


def safe_filename(name: str) -> str:
    base = Path(name).name
    base = re.sub(r"[^A-Za-z0-9._ -]+", "_", base).strip(" .") or "file"
    if len(base) > 100:
        stem, dot, ext = base.rpartition(".")
        base = f"{stem[:99 - len(ext)]}.{ext}" if dot and 0 < len(ext) <= 8 else base[:100]
    return base


class IngestionService:
    def __init__(self, db: Database, embedder: Embedder, store: VectorStore, files_dir: Path, params: ChunkParams, *,
                 max_upload_bytes: int = 50 * 1024 * 1024, processing_params: dict[str, Any] | None = None):
        self.db, self.embedder, self.store, self.files_dir, self.params = db, embedder, store, Path(files_dir), params
        self.max_upload_bytes = max_upload_bytes
        self._processing_params = processing_params or {}
        self._locks: dict[str, threading.Lock] = defaultdict(threading.Lock)
        self._master = threading.Lock()

    # ---- fingerprint ------------------------------------------------------------------------------------------
    @property
    def fingerprint(self) -> str:
        payload = {"extract": EXTRACTOR_VERSION, "clean": CLEAN_VERSION, "chunk": CHUNKER_VERSION, "params": self._processing_params,
                   "chunk_params": asdict(self.params),
                   "embedder": self.embedder.fingerprint}
        return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()[:16]

    def is_stale(self, document: dict[str, Any]) -> bool:
        return document.get("active_version") is not None and document.get("fingerprint") != self.fingerprint

    def _lock(self, document_id: str) -> threading.Lock:
        with self._master:
            return self._locks[document_id]

    # ---- registration (fast, called by the API) ------------------------------------------------------------------
    def _validate_upload(self, filename: str, data: bytes) -> tuple[str, str]:
        file_type = file_type_for(filename)
        if not data:
            raise BadRequest("The file is empty.")
        if len(data) > self.max_upload_bytes:
            raise FileTooLarge(f"The file is larger than the {self.max_upload_bytes // (1024 * 1024)} MB limit.")
        return file_type, hashlib.sha256(data).hexdigest()

    def _store_file(self, document_id: str, version: int, filename: str, data: bytes) -> Path:
        d = self.files_dir / document_id
        d.mkdir(parents=True, exist_ok=True)
        path = d / f"v{version}_{safe_filename(filename)}"
        path.write_bytes(data)
        return path

    def register_upload(self, filename: str, data: bytes, *, collection_id: str | None = None, tags: list[str] | None = None,
                        doc_date: str | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
        file_type, sha = self._validate_upload(filename, data)
        dup = self.db.find_by_hash(sha)
        if dup:
            raise DuplicateDocument(f"'{dup['name']}' already contains exactly this file.", dup["document_id"])
        doc = self.db.create_document(name=display_name(filename), file_type=file_type, collection_id=collection_id, tags=tags, doc_date=doc_date)
        try:
            ver = self.db.create_version(document_id=doc["id"], filename=display_name(filename), sha256=sha, size_bytes=len(data), stored_path=None)
            path = self._store_file(doc["id"], ver["version"], filename, data)
            self.db.update_version(doc["id"], ver["version"], stored_path=str(path))
        except Exception:
            self.db.delete_document(doc["id"])
            shutil.rmtree(self.files_dir / doc["id"], ignore_errors=True)
            raise
        return self.db.get_document(doc["id"]), self.db.get_version(doc["id"], ver["version"])

    def register_update(self, document_id: str, filename: str, data: bytes) -> tuple[dict[str, Any], dict[str, Any]]:
        doc = self.db.get_document(document_id)
        if doc["status"] in ("queued", "processing"):
            raise Busy(f"'{doc['name']}' is still being processed.")
        file_type, sha = self._validate_upload(filename, data)
        dup = self.db.find_by_hash(sha)
        if dup:
            raise DuplicateDocument(
                "This file is identical to the current version." if dup["document_id"] == document_id
                else f"'{dup['name']}' already contains exactly this file.", dup["document_id"])
        ver = self.db.create_version(document_id=document_id, filename=display_name(filename), sha256=sha, size_bytes=len(data), stored_path=None)
        path = self._store_file(document_id, ver["version"], filename, data)
        self.db.update_version(document_id, ver["version"], stored_path=str(path))
        self.db.update_document(document_id, status="queued", last_error=None)  # file_type changes at the swap
        return self.db.get_document(document_id), self.db.get_version(document_id, ver["version"])

    def register_reindex(self, document_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
        """New version from the stored file of the active version, processed with the current configuration."""
        doc = self.db.get_document(document_id)
        if doc["status"] in ("queued", "processing"):
            raise Busy(f"'{doc['name']}' is still being processed.")
        source = None
        active = doc["active_version"]
        for v in self.db.list_versions(document_id):
            usable = v["stored_path"] and Path(v["stored_path"]).is_file()
            if usable and (v["version"] == active if active is not None else v["status"] in ("indexed", "failed")):
                source = v
                break
        if source is None:
            raise BadRequest("The original file is no longer stored, so this document cannot be re-indexed. Upload it again.")
        data = Path(source["stored_path"]).read_bytes()
        ver = self.db.create_version(document_id=document_id, filename=source["filename"], sha256=source["sha256"], size_bytes=len(data), stored_path=None)
        path = self._store_file(document_id, ver["version"], source["filename"], data)
        self.db.update_version(document_id, ver["version"], stored_path=str(path))
        self.db.update_document(document_id, status="queued", last_error=None)
        return self.db.get_document(document_id), self.db.get_version(document_id, ver["version"])

    def register_retry(self, document_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
        doc = self.db.get_document(document_id)
        if doc["status"] in ("queued", "processing"):
            raise Busy(f"'{doc['name']}' is still being processed.")
        active = doc["active_version"]
        failed = [v for v in self.db.list_versions(document_id) if v["status"] == "failed" and (active is None or v["version"] > active)]
        if not failed:
            raise BadRequest("There is no failed version to retry.")
        v = failed[0]
        if not (v["stored_path"] and Path(v["stored_path"]).is_file()):
            raise BadRequest("The stored file is missing. Upload the document again.")
        self.db.update_version(document_id, v["version"], status="queued", error=None)
        self.db.update_document(document_id, status="queued", last_error=None)
        return self.db.get_document(document_id), self.db.get_version(document_id, v["version"])

    # ---- processing (slow, called by the worker) ---------------------------------------------------------------
    def process(self, document_id: str, version: int) -> bool:
        """Extract, chunk, embed and index one version. Never raises for expected failures; returns True on success."""
        with self._lock(document_id):
            try:
                doc = self.db.get_document(document_id)
                ver = self.db.get_version(document_id, version)
            except NotFound:
                return False  # deleted while queued
            started = time.perf_counter()
            self.db.update_version(document_id, version, status="processing", error=None)
            self.db.update_document(document_id, status="processing")
            upserted: list[str] = []
            try:
                path = Path(ver["stored_path"] or "")
                if not path.is_file():
                    raise ExtractionError("The stored file is missing.")
                file_type = file_type_for(ver["filename"] or path.name)
                extracted = extract(path, file_type)
                drafts = chunk_sections(extracted.sections, self.params)
                if not drafts:
                    raise ExtractionError("The document produced no searchable text.")
                texts = [f"{d.heading}\n{d.text}" if d.heading else d.text for d in drafts]
                vectors = self.embedder.embed_documents(texts)
                ids = [chunk_id(document_id, version, d.idx) for d in drafts]
                metas = [{"document_id": document_id, "version": version} for _ in drafts]
                upserted = ids  # set first: a failure part-way through the upsert must still roll back the batches already written
                self.store.upsert(ids, vectors, metas)
                old_version = doc["active_version"]
                old_ids = self.db.list_chunk_ids(document_id, old_version) if old_version is not None and old_version != version else []
                rows = [dict(id=i, document_id=document_id, version=version, idx=d.idx, page_start=d.page_start, page_end=d.page_end,
                             heading=d.heading, section_idx=d.section_idx, char_start=d.char_start, char_end=d.char_end, text=d.text)
                        for i, d in zip(ids, drafts)]
                with self.db.transaction() as conn:
                    self.db.insert_chunks(rows, conn=conn)
                    if old_version is not None and old_version != version:
                        self.db.delete_chunks(document_id, old_version, conn=conn)
                        self.db.update_version(document_id, old_version, status="superseded", chunk_count=0)
                    self.db.update_version(document_id, version, status="indexed", chunk_count=len(rows), page_count=extracted.page_count,
                                           fingerprint=self.fingerprint, error=None, indexed_at=now_iso(),
                                           ingestion_seconds=round(time.perf_counter() - started, 3))
                    self.db.update_document(document_id, status="indexed", active_version=version, last_error=None,
                                            file_type=file_type)
                if old_ids:  # after the swap: the old version is already invisible; now free its vectors and file
                    self._safe(lambda: self.store.delete(old_ids), "delete old vectors")
                    self._remove_old_files(document_id, keep_version=version)
                log.info("indexed %s v%d: %d chunks in %.2fs", doc["name"], version, len(rows), time.perf_counter() - started)
                return True
            except Exception as exc:
                msg = exc.args[0] if isinstance(exc, PkbError) and exc.args else f"{type(exc).__name__}: {exc}"
                log.warning("ingestion failed for %s v%d: %s", document_id, version, msg)
                if upserted:
                    self._safe(lambda: self.store.delete(upserted), "roll back vectors")
                self._safe(lambda: self.db.delete_chunks(document_id, version), "roll back chunks")
                self.db.update_version(document_id, version, status="failed", error=str(msg)[:500], chunk_count=0)
                current = self.db.get_document(document_id)
                if current["active_version"] is not None:  # a failed update never takes the old version offline
                    self.db.update_document(document_id, status="indexed", last_error=f"Update to version {version} failed: {str(msg)[:300]}")
                else:
                    self.db.update_document(document_id, status="failed", last_error=str(msg)[:500])
                return False

    @staticmethod
    def _safe(fn, what: str) -> None:
        try:
            fn()
        except Exception as exc:  # cleanup must not mask the original outcome
            log.warning("cleanup step failed (%s): %s", what, exc)

    def _remove_old_files(self, document_id: str, keep_version: int) -> None:
        for v in self.db.list_versions(document_id):
            if v["version"] != keep_version and v["stored_path"]:
                self._safe(lambda p=v["stored_path"]: Path(p).unlink(missing_ok=True), "remove old file")

    # ---- delete --------------------------------------------------------------------------------------------------
    def delete_document(self, document_id: str) -> None:
        doc = self.db.get_document(document_id)
        lock = self._lock(document_id)
        if not lock.acquire(blocking=False):
            raise Busy(f"'{doc['name']}' is being processed; wait for it to finish.")
        try:
            self.db.delete_document(document_id)  # SQLite first: the document and its chunks vanish from every search at once
            self._safe(lambda: self.store.delete_document(document_id), "delete vectors")
            shutil.rmtree(self.files_dir / document_id, ignore_errors=True)
        finally:
            lock.release()

    # ---- startup recovery ------------------------------------------------------------------------------------------
    def recover_interrupted(self) -> list[tuple[str, int]]:
        """Versions left 'processing' by a crash/restart are marked failed (retry is offered). Returns still-queued versions
        so the caller can re-submit them."""
        requeue: list[tuple[str, int]] = []
        for v in self.db.unfinished_versions():
            if v["status"] == "queued":
                requeue.append((v["document_id"], v["version"]))
                continue
            self.db.update_version(v["document_id"], v["version"], status="failed", error="Interrupted by an application restart.")
            self._safe(lambda v=v: self.db.delete_chunks(v["document_id"], v["version"]), "clear partial chunks")
            doc = self.db.get_document(v["document_id"])
            if doc["active_version"] is not None:
                self.db.update_document(v["document_id"], status="indexed", last_error=f"Update to version {v['version']} was interrupted.")
            else:
                self.db.update_document(v["document_id"], status="failed", last_error="Interrupted by an application restart.")
        return requeue

    # ---- integrity -----------------------------------------------------------------------------------------------------
    def check_index(self, *, repair: bool = False) -> dict[str, Any]:
        """Compare SQLite chunks with the vector store. Reports (and with repair=True removes) obsolete or orphaned entries;
        documents whose vectors are missing need a reindex."""
        if repair and self.db.unfinished_versions():
            raise Busy("Documents are still being processed. Run the repair when the library is idle.")
        docs = {d["id"]: d for d in self.db.list_documents()}
        sql_chunks = self.db.all_chunk_ids()
        active_ids = {cid for cid, (did, ver) in sql_chunks.items() if did in docs and docs[did]["active_version"] == ver}
        obsolete_sql = sorted(set(sql_chunks) - active_ids)
        vec_ids = set(self.store.all_ids())
        orphan_vectors = sorted(vec_ids - active_ids)
        missing_vectors = sorted(active_ids - vec_ids)
        needs_reindex = sorted({sql_chunks[c][0] for c in missing_vectors})
        stale = sorted(d["id"] for d in docs.values() if self.is_stale(d))
        if repair:
            for cid in obsolete_sql:
                did, ver = sql_chunks[cid]
                self.db.delete_chunks(did, ver)
            if orphan_vectors:
                self.store.delete(orphan_vectors)
        return {
            "ok": not (obsolete_sql or orphan_vectors or missing_vectors) and self.db.fts_integrity(),
            "documents": len(docs), "sqlite_chunks": len(sql_chunks), "active_chunks": len(active_ids), "vectors": len(vec_ids),
            "obsolete_sqlite_chunks": len(obsolete_sql), "orphan_vectors": len(orphan_vectors), "missing_vectors": len(missing_vectors),
            "documents_needing_reindex": needs_reindex, "stale_documents": stale, "fts_ok": self.db.fts_integrity(), "repaired": repair,
        }
