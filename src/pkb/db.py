"""SQLite persistence: the source of truth for documents, versions, chunks, collections and query history.

Chunks are mirrored into an FTS5 table (external content, Porter stemming) that provides BM25 sparse retrieval. A chunk row
is immutable; "updating" a document means inserting a new version's chunks and deleting the old version's chunks in one
transaction, so searches never see both. Deleting chunk rows (explicitly, never by FK cascade) removes their FTS entries via
triggers."""

from __future__ import annotations

import json
import re
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Sequence

from pkb.errors import BadRequest, NotFound
from pkb.textutil import STOPWORDS

SCHEMA_VERSION = 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS collections (
    id TEXT PRIMARY KEY, name TEXT NOT NULL UNIQUE COLLATE NOCASE, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    file_type TEXT NOT NULL,
    collection_id TEXT REFERENCES collections(id) ON DELETE SET NULL,
    status TEXT NOT NULL,              -- queued | processing | indexed | failed
    active_version INTEGER,            -- version whose chunks are searchable (NULL until first success)
    tags TEXT NOT NULL DEFAULT '[]',
    doc_date TEXT,
    last_error TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS document_versions (
    document_id TEXT NOT NULL REFERENCES documents(id),
    version INTEGER NOT NULL,
    filename TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    size_bytes INTEGER NOT NULL,
    stored_path TEXT,
    status TEXT NOT NULL,              -- queued | processing | indexed | failed | superseded
    page_count INTEGER,
    chunk_count INTEGER NOT NULL DEFAULT 0,
    fingerprint TEXT,
    error TEXT,
    created_at TEXT NOT NULL,
    indexed_at TEXT,
    ingestion_seconds REAL,
    PRIMARY KEY (document_id, version));
CREATE INDEX IF NOT EXISTS idx_versions_sha ON document_versions(sha256);
CREATE TABLE IF NOT EXISTS chunks (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    version INTEGER NOT NULL,
    idx INTEGER NOT NULL,
    page_start INTEGER,
    page_end INTEGER,
    heading TEXT NOT NULL DEFAULT '',
    section_idx INTEGER NOT NULL DEFAULT 0,
    char_start INTEGER NOT NULL DEFAULT 0,
    char_end INTEGER NOT NULL DEFAULT 0,
    text TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_chunks_doc ON chunks(document_id, version);
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    text, heading, content='chunks', content_rowid='rowid', tokenize='porter unicode61');
CREATE TRIGGER IF NOT EXISTS chunks_ai AFTER INSERT ON chunks BEGIN
    INSERT INTO chunks_fts(rowid, text, heading) VALUES (new.rowid, new.text, new.heading);
END;
CREATE TRIGGER IF NOT EXISTS chunks_ad AFTER DELETE ON chunks BEGIN
    INSERT INTO chunks_fts(chunks_fts, rowid, text, heading) VALUES ('delete', old.rowid, old.text, old.heading);
END;
CREATE TABLE IF NOT EXISTS queries (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    question TEXT NOT NULL,
    arm TEXT NOT NULL,
    status TEXT NOT NULL,
    answer TEXT NOT NULL DEFAULT '',
    response_json TEXT NOT NULL,
    total_ms REAL NOT NULL DEFAULT 0);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


def fts_query(text: str, *, max_terms: int = 24) -> str:
    """Build an FTS5 MATCH expression: quoted content words joined by OR. Empty string if nothing usable."""
    seen: list[str] = []
    for w in re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", text.lower()):
        if (len(w) >= 2 or w.isdigit()) and w not in STOPWORDS and w not in seen:
            seen.append(w)
    return " OR ".join(f'"{w}"' for w in seen[:max_terms])


class Database:
    def __init__(self, path: Path | str):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path, check_same_thread=False, isolation_level=None)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        with self._lock:
            self._conn.execute("PRAGMA foreign_keys=ON")
            self._conn.execute("PRAGMA busy_timeout=5000")
            if self.path != ":memory:":
                self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.executescript(SCHEMA)
            self._conn.execute("INSERT OR IGNORE INTO meta(key, value) VALUES ('schema_version', ?)", (str(SCHEMA_VERSION),))

    # ---- plumbing ---------------------------------------------------------------------------------------------
    def close(self) -> None:
        with self._lock:
            self._conn.close()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                yield self._conn
            except BaseException:
                self._conn.execute("ROLLBACK")
                raise
            else:
                self._conn.execute("COMMIT")

    def _all(self, sql: str, args: Sequence[Any] = ()) -> list[dict[str, Any]]:
        with self._lock:
            return [dict(r) for r in self._conn.execute(sql, args).fetchall()]

    def _one(self, sql: str, args: Sequence[Any] = ()) -> dict[str, Any] | None:
        with self._lock:
            r = self._conn.execute(sql, args).fetchone()
            return dict(r) if r else None

    def _run(self, sql: str, args: Sequence[Any] = ()) -> int:
        with self._lock:
            return self._conn.execute(sql, args).rowcount

    # ---- collections ------------------------------------------------------------------------------------------
    def create_collection(self, name: str) -> dict[str, Any]:
        name = name.strip()
        if not name or len(name) > 60:
            raise BadRequest("Collection names must be 1-60 characters.")
        try:
            cid = new_id("col")
            self._run("INSERT INTO collections(id, name, created_at) VALUES (?,?,?)", (cid, name, now_iso()))
        except sqlite3.IntegrityError:
            raise BadRequest(f"A collection named '{name}' already exists.") from None
        return self.get_collection(cid)

    def get_collection(self, cid: str) -> dict[str, Any]:
        row = self._one("SELECT * FROM collections WHERE id=?", (cid,))
        if row is None:
            raise NotFound(f"Collection {cid} not found.")
        return row

    def list_collections(self) -> list[dict[str, Any]]:
        return self._all("""SELECT c.*, (SELECT COUNT(*) FROM documents d WHERE d.collection_id=c.id) AS document_count
                            FROM collections c ORDER BY c.name COLLATE NOCASE""")

    def delete_collection(self, cid: str) -> None:
        self.get_collection(cid)
        self._run("DELETE FROM collections WHERE id=?", (cid,))  # documents keep existing (collection_id -> NULL)

    # ---- documents --------------------------------------------------------------------------------------------
    def create_document(self, *, name: str, file_type: str, collection_id: str | None = None, tags: list[str] | None = None,
                        doc_date: str | None = None, status: str = "queued") -> dict[str, Any]:
        if collection_id:
            self.get_collection(collection_id)
        did, ts = new_id("doc"), now_iso()
        self._run("""INSERT INTO documents(id, name, file_type, collection_id, status, tags, doc_date, created_at, updated_at)
                     VALUES (?,?,?,?,?,?,?,?,?)""",
                  (did, name, file_type, collection_id, status, json.dumps(tags or []), doc_date, ts, ts))
        return self.get_document(did)

    @staticmethod
    def _doc(row: dict[str, Any]) -> dict[str, Any]:
        row["tags"] = json.loads(row.get("tags") or "[]")
        return row

    def get_document(self, did: str) -> dict[str, Any]:
        row = self._one("""SELECT d.*, c.name AS collection_name,
                                  (SELECT COUNT(*) FROM chunks k WHERE k.document_id=d.id AND k.version=d.active_version) AS chunk_count,
                                  (SELECT v.page_count FROM document_versions v WHERE v.document_id=d.id AND v.version=d.active_version) AS page_count,
                                  (SELECT v.size_bytes FROM document_versions v WHERE v.document_id=d.id ORDER BY v.version DESC LIMIT 1) AS size_bytes,
                                  (SELECT v.fingerprint FROM document_versions v WHERE v.document_id=d.id AND v.version=d.active_version) AS fingerprint,
                                  (SELECT MAX(v.version) FROM document_versions v WHERE v.document_id=d.id) AS latest_version
                           FROM documents d LEFT JOIN collections c ON c.id=d.collection_id WHERE d.id=?""", (did,))
        if row is None:
            raise NotFound(f"Document {did} not found.")
        return self._doc(row)

    def list_documents(self, *, q: str | None = None, collection_id: str | None = None, status: str | None = None) -> list[dict[str, Any]]:
        where, args = [], []
        if q:
            where.append("(d.name LIKE ? OR d.tags LIKE ?)")
            args += [f"%{q}%", f"%{q}%"]
        if collection_id:
            where.append("d.collection_id=?")
            args.append(collection_id)
        if status:
            where.append("d.status=?")
            args.append(status)
        rows = self._all(f"""SELECT d.id FROM documents d {'WHERE ' + ' AND '.join(where) if where else ''}
                             ORDER BY d.updated_at DESC, d.name""", args)
        return [self.get_document(r["id"]) for r in rows]

    def update_document(self, did: str, **fields: Any) -> dict[str, Any]:
        allowed = {"name", "collection_id", "status", "active_version", "tags", "doc_date", "last_error", "file_type"}
        bad = set(fields) - allowed
        if bad:
            raise ValueError(f"cannot update {sorted(bad)}")
        if "collection_id" in fields and fields["collection_id"]:
            self.get_collection(fields["collection_id"])
        if "tags" in fields:
            fields["tags"] = json.dumps(fields["tags"] or [])
        if fields:
            sets = ", ".join(f"{k}=?" for k in fields)
            self._run(f"UPDATE documents SET {sets}, updated_at=? WHERE id=?", (*fields.values(), now_iso(), did))
        return self.get_document(did)

    def delete_document(self, did: str) -> None:
        """Remove chunks (firing the FTS triggers), versions and the document row. Vector-store cleanup is the caller's job."""
        self.get_document(did)
        with self.transaction() as c:
            c.execute("DELETE FROM chunks WHERE document_id=?", (did,))
            c.execute("DELETE FROM document_versions WHERE document_id=?", (did,))
            c.execute("DELETE FROM documents WHERE id=?", (did,))

    def find_by_hash(self, sha256: str) -> dict[str, Any] | None:
        """A live (not failed/superseded) version with identical file bytes, if any."""
        return self._one("""SELECT v.document_id, v.version, v.status, d.name FROM document_versions v
                            JOIN documents d ON d.id=v.document_id
                            WHERE v.sha256=? AND v.status IN ('queued','processing','indexed')
                            ORDER BY v.created_at LIMIT 1""", (sha256,))

    # ---- versions ---------------------------------------------------------------------------------------------
    def create_version(self, *, document_id: str, filename: str, sha256: str, size_bytes: int, stored_path: str | None) -> dict[str, Any]:
        with self.transaction() as c:
            n = c.execute("SELECT COALESCE(MAX(version), 0) + 1 FROM document_versions WHERE document_id=?", (document_id,)).fetchone()[0]
            c.execute("""INSERT INTO document_versions(document_id, version, filename, sha256, size_bytes, stored_path, status, created_at)
                         VALUES (?,?,?,?,?,?,'queued',?)""", (document_id, n, filename, sha256, size_bytes, stored_path, now_iso()))
        return self.get_version(document_id, n)

    def get_version(self, document_id: str, version: int) -> dict[str, Any]:
        row = self._one("SELECT * FROM document_versions WHERE document_id=? AND version=?", (document_id, version))
        if row is None:
            raise NotFound(f"Version {version} of {document_id} not found.")
        return row

    def list_versions(self, document_id: str) -> list[dict[str, Any]]:
        return self._all("SELECT * FROM document_versions WHERE document_id=? ORDER BY version DESC", (document_id,))

    def update_version(self, document_id: str, version: int, **fields: Any) -> None:
        allowed = {"status", "page_count", "chunk_count", "fingerprint", "error", "indexed_at", "ingestion_seconds", "stored_path"}
        bad = set(fields) - allowed
        if bad:
            raise ValueError(f"cannot update {sorted(bad)}")
        sets = ", ".join(f"{k}=?" for k in fields)
        self._run(f"UPDATE document_versions SET {sets} WHERE document_id=? AND version=?", (*fields.values(), document_id, version))

    def unfinished_versions(self) -> list[dict[str, Any]]:
        return self._all("SELECT * FROM document_versions WHERE status IN ('queued','processing')")

    # ---- chunks -----------------------------------------------------------------------------------------------
    def insert_chunks(self, rows: Sequence[dict[str, Any]], *, conn: sqlite3.Connection | None = None) -> None:
        sql = """INSERT INTO chunks(id, document_id, version, idx, page_start, page_end, heading, section_idx, char_start, char_end, text)
                 VALUES (:id, :document_id, :version, :idx, :page_start, :page_end, :heading, :section_idx, :char_start, :char_end, :text)"""
        if conn is not None:
            conn.executemany(sql, rows)
        else:
            with self.transaction() as c:
                c.executemany(sql, rows)

    def delete_chunks(self, document_id: str, version: int | None = None, *, conn: sqlite3.Connection | None = None) -> int:
        sql, args = "DELETE FROM chunks WHERE document_id=?", [document_id]
        if version is not None:
            sql += " AND version=?"
            args.append(version)
        if conn is not None:
            return conn.execute(sql, args).rowcount
        with self.transaction() as c:
            return c.execute(sql, args).rowcount

    def list_chunk_ids(self, document_id: str, version: int | None = None) -> list[str]:
        sql, args = "SELECT id FROM chunks WHERE document_id=?", [document_id]
        if version is not None:
            sql += " AND version=?"
            args.append(version)
        return [r["id"] for r in self._all(sql + " ORDER BY idx", args)]

    def all_chunk_ids(self) -> dict[str, tuple[str, int]]:
        """chunk id -> (document id, version) for every stored chunk."""
        return {r["id"]: (r["document_id"], r["version"]) for r in self._all("SELECT id, document_id, version FROM chunks")}

    _PASSAGE_SQL = """SELECT c.id AS chunk_id, c.document_id, d.name AS document_name, c.version, c.idx, c.page_start AS page,
                             c.heading, c.text, d.doc_date
                      FROM chunks c JOIN documents d ON d.id=c.document_id AND d.active_version=c.version"""

    def get_passages(self, chunk_ids: Sequence[str]) -> dict[str, dict[str, Any]]:
        """Chunks of ACTIVE versions only (obsolete versions are invisible even if a stale vector still points at them)."""
        out: dict[str, dict[str, Any]] = {}
        ids = list(chunk_ids)
        for i in range(0, len(ids), 500):
            part = ids[i:i + 500]
            marks = ",".join("?" * len(part))
            for r in self._all(f"{self._PASSAGE_SQL} WHERE c.id IN ({marks})", part):
                out[r["chunk_id"]] = r
        return out

    def list_passages(self, document_id: str) -> list[dict[str, Any]]:
        return self._all(f"{self._PASSAGE_SQL} WHERE c.document_id=? ORDER BY c.idx", (document_id,))

    def sparse_search(self, query: str, limit: int, document_ids: Sequence[str] | None = None) -> list[tuple[str, float]]:
        """BM25 over active chunks. Returns (chunk id, score) with higher = better."""
        match = fts_query(query)
        if not match:
            return []
        sql = """SELECT c.id AS id, -bm25(chunks_fts, 1.0, 0.6) AS score
                 FROM chunks_fts JOIN chunks c ON c.rowid=chunks_fts.rowid
                 JOIN documents d ON d.id=c.document_id AND d.active_version=c.version
                 WHERE chunks_fts MATCH ?"""
        args: list[Any] = [match]
        if document_ids is not None:
            if not document_ids:
                return []
            sql += f" AND c.document_id IN ({','.join('?' * len(document_ids))})"
            args += list(document_ids)
        sql += " ORDER BY bm25(chunks_fts, 1.0, 0.6) LIMIT ?"
        args.append(limit)
        return [(r["id"], float(r["score"])) for r in self._all(sql, args)]

    def active_documents(self, document_ids: Sequence[str] | None = None) -> list[dict[str, Any]]:
        """(id, name) of documents that have an active version, optionally limited to `document_ids`."""
        sql, args = "SELECT id, name FROM documents WHERE active_version IS NOT NULL", []
        if document_ids is not None:
            if not document_ids:
                return []
            sql += f" AND id IN ({','.join('?' * len(document_ids))})"
            args += list(document_ids)
        return self._all(sql + " ORDER BY id", args)

    def document_chunk_ids(self, document_ids: Sequence[str], per_doc: int = 3) -> dict[str, list[str]]:
        """The first `per_doc` active chunk ids of each document, in reading order."""
        out: dict[str, list[str]] = {}
        for did in document_ids:
            rows = self._all("""SELECT c.id FROM chunks c JOIN documents d ON d.id=c.document_id AND d.active_version=c.version
                                WHERE c.document_id=? ORDER BY c.idx LIMIT ?""", (did, per_doc))
            out[did] = [r["id"] for r in rows]
        return out

    def searchable_document_ids(self, *, collection_ids: Sequence[str] | None = None, document_ids: Sequence[str] | None = None) -> list[str]:
        """Documents with an active version, optionally restricted by collection and/or explicit ids."""
        sql, args = "SELECT id FROM documents WHERE active_version IS NOT NULL", []
        if collection_ids:
            sql += f" AND collection_id IN ({','.join('?' * len(collection_ids))})"
            args += list(collection_ids)
        if document_ids:
            sql += f" AND id IN ({','.join('?' * len(document_ids))})"
            args += list(document_ids)
        return [r["id"] for r in self._all(sql, args)]

    def fts_integrity(self) -> bool:
        """True if the FTS index matches the chunks table."""
        try:
            with self._lock:
                self._conn.execute("INSERT INTO chunks_fts(chunks_fts, rank) VALUES('integrity-check', 1)")
            return True
        except sqlite3.DatabaseError:
            return False

    # ---- query history ----------------------------------------------------------------------------------------
    def add_query(self, *, question: str, arm: str, status: str, answer: str, response: dict[str, Any], total_ms: float) -> str:
        qid = new_id("qry")
        self._run("INSERT INTO queries(id, created_at, question, arm, status, answer, response_json, total_ms) VALUES (?,?,?,?,?,?,?,?)",
                  (qid, now_iso(), question, arm, status, answer, json.dumps(response, default=str), total_ms))
        return qid

    def list_queries(self, limit: int = 50) -> list[dict[str, Any]]:
        return self._all("SELECT id, created_at, question, arm, status, answer, total_ms FROM queries ORDER BY created_at DESC, rowid DESC LIMIT ?", (limit,))

    def get_query(self, qid: str) -> dict[str, Any]:
        row = self._one("SELECT * FROM queries WHERE id=?", (qid,))
        if row is None:
            raise NotFound(f"Query {qid} not found.")
        row["response"] = json.loads(row.pop("response_json"))
        return row

    def delete_query(self, qid: str) -> None:
        self.get_query(qid)
        self._run("DELETE FROM queries WHERE id=?", (qid,))

    def clear_queries(self) -> int:
        return self._run("DELETE FROM queries")

    # ---- stats -------------------------------------------------------------------------------------------------
    def stats(self) -> dict[str, int]:
        one = lambda sql: self._one(sql)["n"]  # noqa: E731
        return {
            "documents": one("SELECT COUNT(*) AS n FROM documents"),
            "indexed": one("SELECT COUNT(*) AS n FROM documents WHERE status='indexed'"),
            "failed": one("SELECT COUNT(*) AS n FROM documents WHERE status='failed'"),
            "processing": one("SELECT COUNT(*) AS n FROM documents WHERE status IN ('queued','processing')"),
            "chunks": one("SELECT COUNT(*) AS n FROM chunks"),
            "collections": one("SELECT COUNT(*) AS n FROM collections"),
            "queries": one("SELECT COUNT(*) AS n FROM queries"),
        }
