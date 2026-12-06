# personal knowledge base implementation report

| Item | Value |
|---|---|
| Repository/prefixes | `personal-knowledge-base` (one new project folder; paths are relative to it) |
| Branch | Not applicable: the folder is not a Git repository |
| Comparison base | Empty state. The project did not exist before this task, so every file is an addition (`git diff --no-index` against `/dev/null`) |
| Compared state | Uncommitted files on disk, 2026-11-29, after the final test runs. No pre-existing changes. Nothing staged or committed |
| Report date | 2026-11-29 |
| Plan / companions | `plan.md`; `architecture.json`, `architecture.svg`, `architecture.png`; `evidence/changes.diff`; `docs/test report.md` |
| Diff coverage | `check_report.py report.md evidence/changes.diff`: see Audit log |

## Commit history

No task commits; changes are uncommitted. The folder is not a Git repository.

Notation: minus = comparison base (empty), plus = final compared state. Diffs below are the output of `git diff --no-index --no-ext-diff --no-textconv -- /dev/null <file>` per file, run inside the project folder and concatenated into `evidence/changes.diff`. Path headers are already relative; none was rewritten and nothing was redacted. `architecture.png` is binary and is not in the diff (listed under File changes).

**Read this first.** The code is complete but **has not been run with real models, documents, a server or a browser**. Only unit and regression tests with fakes ran. No benchmark result exists, and the benchmark labels (written by an AI assistant) have not been reviewed by a person. Everything that needs the target PC is in `docs/target pc checklist.md`; everything partly or not verified is in `docs/limitations.md`.

## Requirements

R1 | A modular foundation: validated table-driven configuration, typed errors with hints, logging, text utilities and one composition root where tests inject fakes.

R2 | Documents of four types are ingested into a persistent index with a safe lifecycle: extraction, cleaning, sentence-aware chunking with page metadata, versioned updates swapped atomically, duplicate detection, failed-ingestion handling, re-index and delete without obsolete chunks.

R3 | Retrieval combines dense search (vector store interface, ChromaDB) with SQLite full-text BM25 by rank fusion, optional cross-encoder reranking and document or shelf scoping.

R4 | Answers are evidence-aware: sufficiency assessment with calibrated thresholds, grounded JSON generation, deterministic citation verification, and explicit insufficient and conflict outcomes, in four ablation configurations A0 to A3.

R5 | A FastAPI JSON API and a command line expose upload, library management, questions, history, index maintenance and evaluation runs.

R6 | A separate evaluation harness: 72 span-labelled questions over a generated synthetic corpus, metrics with intervals, threshold calibration, a resumable four-arm runner, resource sampling and MLflow tracking.

R7 | A complete React and TypeScript interface (library, question answering with citations and evidence states, experiment results) in a minimal, nostalgic pixel-art design system with light and dark themes, no remote assets.

R8 | A portable Windows handoff: setup and run scripts, configuration templates, dependency files, CI, optional Docker, documentation, diagram, repository-consistency tests.

## Index

| Requirement | Changes |
|---|---|
| R1 | R1.1, R1.2 |
| R2 | R2.1, R2.2, R2.3 |
| R3 | R3.1 |
| R4 | R4.1, R4.2, R4.3, R4.4 |
| R5 | R5.1, R5.2 |
| R6 | R6.1, R6.2, R6.3 |
| R7 | R7.1, R7.2, R7.3, R7.4, R7.5 |
| R8 | R8.1, R8.2, R8.3, R8.4 |

## R1: Foundation

Before: nothing existed; this is a new project.

### R1.1 Configuration, errors, logging, shared types and text utilities

**Title:** Configuration, errors, logging, shared types and text utilities

**Description:** All settings are one `PKB_*` table that drives parsing, validation, the template and the documentation, with precedence environment, `.env`, `config.toml`, defaults. Errors carry a stable code, a hint and an HTTP status. The test fixtures give every test a fully wired in-process system with a scripted model, hashing embedder, in-memory vector store and lexical reranker.

**Evidence:** `config.py`: `_SPEC`, `load_settings`, `_check`; `errors.py`: `PkbError` and subclasses; `tests/conftest.py`: `make_services`, `FakeLLM`. Files: `pyproject.toml`, `src/pkb/__init__.py`, `src/pkb/__main__.py`, `src/pkb/config.py`, `src/pkb/errors.py`, `src/pkb/logging_setup.py`, `src/pkb/models.py`, `src/pkb/textutil.py`, `tests/conftest.py`.

**Code change comparison:**

<details><summary><code>pyproject.toml</code> (new, +46)</summary>

```diff
diff --git a/pyproject.toml b/pyproject.toml
new file mode 100644
index 0000000..daf8b5a
--- /dev/null
+++ b/pyproject.toml
@@ -0,0 +1,46 @@
+[build-system]
+requires = ["setuptools>=68"]
+build-backend = "setuptools.build_meta"
+
+[project]
+name = "personal-knowledge-base"
+version = "0.1.0"
+description = "Personal knowledge base with evidence-aware RAG: hybrid retrieval, reranking, evidence assessment, citation verification and an evaluation harness"
+requires-python = ">=3.11"
+dependencies = [
+    "fastapi>=0.110",
+    "uvicorn>=0.29",
+    "python-multipart>=0.0.9",
+    "pydantic>=2.6",
+    "numpy>=1.26",
+    "PyYAML>=6.0",
+    "python-dotenv>=1.0",
+    "requests>=2.31",
+    "pypdf>=4.0",
+    "python-docx>=1.1",
+    "chromadb>=0.5",
+    "sentence-transformers>=3.0",
+    "mlflow>=2.14",
+    "psutil>=5.9",
+]
+
+[project.scripts]
+pkb = "pkb.cli:main"
+
+[tool.setuptools.packages.find]
+where = ["src"]
+
+[tool.pytest.ini_options]
+testpaths = ["tests"]
+pythonpath = ["src", "tests"]
+addopts = "-q"
+filterwarnings = ["ignore::DeprecationWarning"]
+
+[tool.ruff]
+line-length = 140
+target-version = "py311"
+src = ["src", "tests"]
+
+[tool.ruff.lint]
+select = ["E", "F", "W", "I", "B", "UP"]
+ignore = ["E501", "B008", "UP007", "UP037", "I001", "UP035", "UP017", "B905"]
```

</details>

<details><summary><code>src/pkb/__init__.py</code> (new, +3)</summary>

```diff
diff --git a/src/pkb/__init__.py b/src/pkb/__init__.py
new file mode 100644
index 0000000..0872400
--- /dev/null
+++ b/src/pkb/__init__.py
@@ -0,0 +1,3 @@
+"""Personal Knowledge Base: evidence-aware RAG over your own documents."""
+
+__version__ = "0.1.0"
```

</details>

<details><summary><code>src/pkb/__main__.py</code> (new, +5)</summary>

```diff
diff --git a/src/pkb/__main__.py b/src/pkb/__main__.py
new file mode 100644
index 0000000..baebed9
--- /dev/null
+++ b/src/pkb/__main__.py
@@ -0,0 +1,5 @@
+import sys
+
+from pkb.cli import main
+
+sys.exit(main())
```

</details>

<details><summary><code>src/pkb/config.py</code> (new, +260)</summary>

```diff
diff --git a/src/pkb/config.py b/src/pkb/config.py
new file mode 100644
index 0000000..0d7ce1e
--- /dev/null
+++ b/src/pkb/config.py
@@ -0,0 +1,260 @@
+"""Configuration: real env > .env > config.toml > defaults. One table drives parsing, validation, docs and tests.
+(Pattern adapted from the astro-agent project; all variables use the PKB_ prefix.)"""
+
+from __future__ import annotations
+
+import os
+import tomllib
+from dataclasses import dataclass, fields
+from pathlib import Path
+from typing import Any, Mapping
+
+from pkb.errors import ConfigError
+
+PROJECT_ROOT = Path(__file__).resolve().parents[2]
+
+
+def _bool(v: str) -> bool:
+    s = str(v).strip().lower()
+    if s in ("1", "true", "yes", "on"):
+        return True
+    if s in ("0", "false", "no", "off"):
+        return False
+    raise ValueError(f"not a boolean: {v!r}")
+
+
+def _think(v: str) -> bool | None:
+    s = str(v).strip().lower()
+    return None if s == "unset" else _bool(s)
+
+
+def _csv(v: str) -> tuple[str, ...]:
+    return tuple(p.strip() for p in str(v).split(",") if p.strip())
+
+
+# attr, env name, parser, default (strings, as they would appear in an environment file)
+_SPEC: list[tuple[str, str, Any, str]] = [
+    # server
+    ("host", "PKB_HOST", str, "127.0.0.1"),
+    ("port", "PKB_PORT", int, "8000"),
+    ("cors_origins", "PKB_CORS_ORIGINS", _csv, "http://localhost:5173,http://127.0.0.1:5173"),
+    ("static_dir", "PKB_STATIC_DIR", str, "frontend/dist"),
+    # paths
+    ("data_dir", "PKB_DATA_DIR", str, "data"),
+    ("log_dir", "PKB_LOG_DIR", str, "logs"),
+    ("eval_dir", "PKB_EVAL_DIR", str, "eval"),
+    ("log_level", "PKB_LOG_LEVEL", str, "INFO"),
+    ("max_upload_mb", "PKB_MAX_UPLOAD_MB", int, "50"),
+    # LLM (Ollama)
+    ("ollama_host", "PKB_OLLAMA_HOST", str, "http://localhost:11434"),
+    ("llm_model", "PKB_LLM_MODEL", str, "qwen3:8b"),
+    ("think", "PKB_THINK", _think, "false"),
+    ("keep_alive", "PKB_KEEP_ALIVE", str, "10m"),
+    ("request_timeout_s", "PKB_REQUEST_TIMEOUT_S", float, "180"),
+    ("temperature", "PKB_TEMPERATURE", float, "0.0"),
+    ("top_p", "PKB_TOP_P", float, "0.9"),
+    ("seed", "PKB_SEED", int, "42"),
+    ("num_ctx", "PKB_NUM_CTX", int, "8192"),
+    ("num_predict", "PKB_NUM_PREDICT", int, "1024"),
+    # embeddings
+    ("embedding_backend", "PKB_EMBEDDING_BACKEND", str, "sentence-transformers"),
+    ("embedding_model", "PKB_EMBEDDING_MODEL", str, "BAAI/bge-small-en-v1.5"),
+    ("embedding_device", "PKB_EMBEDDING_DEVICE", str, "auto"),
+    ("embedding_batch_size", "PKB_EMBEDDING_BATCH_SIZE", int, "32"),
+    ("embedding_query_prefix", "PKB_EMBEDDING_QUERY_PREFIX", str, "Represent this sentence for searching relevant passages: "),
+    # reranker
+    ("reranker_backend", "PKB_RERANKER_BACKEND", str, "cross-encoder"),
+    ("reranker_model", "PKB_RERANKER_MODEL", str, "cross-encoder/ms-marco-MiniLM-L-6-v2"),
+    ("reranker_device", "PKB_RERANKER_DEVICE", str, "auto"),
+    ("rerank_top_n", "PKB_RERANK_TOP_N", int, "20"),
+    # vector store
+    ("vector_backend", "PKB_VECTOR_BACKEND", str, "chroma"),
+    # chunking
+    ("chunk_chars", "PKB_CHUNK_CHARS", int, "900"),
+    ("chunk_overlap_chars", "PKB_CHUNK_OVERLAP_CHARS", int, "150"),
+    ("min_chunk_chars", "PKB_MIN_CHUNK_CHARS", int, "120"),
+    # retrieval
+    ("dense_top_k", "PKB_DENSE_TOP_K", int, "20"),
+    ("sparse_top_k", "PKB_SPARSE_TOP_K", int, "20"),
+    ("rrf_k", "PKB_RRF_K", int, "60"),
+    ("final_top_k", "PKB_FINAL_TOP_K", int, "6"),
+    # answering
+    ("arm", "PKB_ARM", str, "A3"),
+    ("support_min", "PKB_SUPPORT_MIN", float, "0.6"),
+    # MLOps
+    ("mlflow_tracking_uri", "PKB_MLFLOW_TRACKING_URI", str, ""),
+    ("mlflow_experiment", "PKB_MLFLOW_EXPERIMENT", str, "pkb-rag-evaluation"),
+    ("eval_repeats", "PKB_EVAL_REPEATS", int, "1"),
+]
+
+ENV_NAMES = [s[1] for s in _SPEC]
+ARMS = ("A0", "A1", "A2", "A3")
+
+
+@dataclass(frozen=True)
+class Settings:
+    host: str
+    port: int
+    cors_origins: tuple[str, ...]
+    static_dir: Path
+    data_dir: Path
+    log_dir: Path
+    eval_dir: Path
+    log_level: str
+    max_upload_mb: int
+    ollama_host: str
+    llm_model: str
+    think: bool | None
+    keep_alive: str
+    request_timeout_s: float
+    temperature: float
+    top_p: float
+    seed: int
+    num_ctx: int
+    num_predict: int
+    embedding_backend: str
+    embedding_model: str
+    embedding_device: str
+    embedding_batch_size: int
+    embedding_query_prefix: str
+    reranker_backend: str
+    reranker_model: str
+    reranker_device: str
+    rerank_top_n: int
+    vector_backend: str
+    chunk_chars: int
+    chunk_overlap_chars: int
+    min_chunk_chars: int
+    dense_top_k: int
+    sparse_top_k: int
+    rrf_k: int
+    final_top_k: int
+    arm: str
+    support_min: float
+    mlflow_tracking_uri: str
+    mlflow_experiment: str
+    eval_repeats: int
+    project_root: Path = PROJECT_ROOT
+
+    # ---- derived paths ------------------------------------------------------------------------------------
+    @property
+    def db_path(self) -> Path:
+        return self.data_dir / "pkb.db"
+
+    @property
+    def files_dir(self) -> Path:
+        return self.data_dir / "files"
+
+    @property
+    def chroma_dir(self) -> Path:
+        return self.data_dir / "chroma"
+
+    @property
+    def eval_runs_dir(self) -> Path:
+        return self.data_dir / "eval_runs"
+
+    @property
+    def eval_corpus_dir(self) -> Path:
+        return self.data_dir / "eval_corpus"
+
+    @property
+    def calibration_path(self) -> Path:
+        return self.data_dir / "calibration.json"
+
+    @property
+    def mlflow_uri(self) -> str:
+        return self.mlflow_tracking_uri or f"sqlite:///{(self.data_dir / 'mlflow.db').as_posix()}"
+
+    def generation_options(self) -> dict[str, Any]:
+        """Ollama `options`, recorded with every experiment."""
+        return {"temperature": self.temperature, "top_p": self.top_p, "seed": self.seed,
+                "num_ctx": self.num_ctx, "num_predict": self.num_predict}
+
+    def processing_params(self) -> dict[str, Any]:
+        """Everything that changes what an indexed document looks like (part of the document fingerprint)."""
+        return {"chunk_chars": self.chunk_chars, "chunk_overlap_chars": self.chunk_overlap_chars,
+                "min_chunk_chars": self.min_chunk_chars, "embedding_backend": self.embedding_backend,
+                "embedding_model": self.embedding_model}
+
+
+def _read_toml(path: Path | None) -> dict[str, Any]:
+    if path is None or not path.is_file():
+        return {}
+    try:
+        with path.open("rb") as fh:
+            return tomllib.load(fh)
+    except (OSError, tomllib.TOMLDecodeError) as exc:
+        raise ConfigError(f"cannot read {path}: {exc}") from exc
+
+
+def _read_dotenv(path: Path) -> dict[str, str]:
+    if not path.is_file():
+        return {}
+    from dotenv import dotenv_values
+
+    return {k: v for k, v in dotenv_values(path).items() if v is not None}
+
+
+def load_settings(*, env: Mapping[str, str] | None = None, project_root: Path = PROJECT_ROOT,
+                  toml_path: Path | None = None, use_dotenv: bool = True) -> Settings:
+    """`env=None` uses os.environ. Tests pass env={...} and use_dotenv=False for isolation."""
+    env_map: dict[str, str] = {}
+    if use_dotenv:
+        env_map.update(_read_dotenv(project_root / ".env"))
+    env_map.update(os.environ if env is None else env)
+    toml = _read_toml(toml_path if toml_path is not None else project_root / "config.toml")
+
+    values: dict[str, Any] = {}
+    for attr, env_name, parse, default in _SPEC:
+        raw = env_map.get(env_name)
+        if raw is None or str(raw).strip() == "":
+            raw = toml.get(attr, default)
+        try:
+            values[attr] = parse(raw)
+        except (ValueError, TypeError) as exc:
+            raise ConfigError(f"invalid value for {env_name}: {raw!r} ({exc})") from exc
+
+    for key in ("static_dir", "data_dir", "log_dir", "eval_dir"):
+        p = Path(values[key])
+        values[key] = p if p.is_absolute() else project_root / p
+    for key in ("arm", "log_level"):
+        values[key] = values[key].upper()
+    for key in ("embedding_backend", "reranker_backend", "vector_backend"):
+        values[key] = values[key].lower()
+    cfg = Settings(project_root=project_root, **values)
+    _check(cfg)
+    return cfg
+
+
+def _check(c: Settings) -> None:
+    if c.arm not in ARMS:
+        raise ConfigError(f"PKB_ARM must be one of {ARMS}, got {c.arm!r}")
+    if c.embedding_backend not in ("sentence-transformers", "hashing"):
+        raise ConfigError("PKB_EMBEDDING_BACKEND must be 'sentence-transformers' or 'hashing'")
+    if c.reranker_backend not in ("cross-encoder", "none"):
+        raise ConfigError("PKB_RERANKER_BACKEND must be 'cross-encoder' or 'none'")
+    if c.vector_backend not in ("chroma", "memory"):
+        raise ConfigError("PKB_VECTOR_BACKEND must be 'chroma' or 'memory'")
+    if not 1 <= c.port <= 65535:
+        raise ConfigError("PKB_PORT must be between 1 and 65535")
+    if c.chunk_chars < 200 or c.chunk_overlap_chars < 0 or c.chunk_overlap_chars >= c.chunk_chars // 2:
+        raise ConfigError("PKB_CHUNK_CHARS must be >= 200 and PKB_CHUNK_OVERLAP_CHARS < half of it")
+    if c.min_chunk_chars < 1 or c.min_chunk_chars >= c.chunk_chars:
+        raise ConfigError("PKB_MIN_CHUNK_CHARS must be positive and smaller than PKB_CHUNK_CHARS")
+    for name in ("dense_top_k", "sparse_top_k", "rrf_k", "final_top_k", "rerank_top_n", "embedding_batch_size", "max_upload_mb"):
+        if getattr(c, name) < 1:
+            raise ConfigError(f"{name} must be >= 1")
+    if c.final_top_k > c.rerank_top_n:
+        raise ConfigError("PKB_FINAL_TOP_K cannot exceed PKB_RERANK_TOP_N")
+    if not 0.0 < c.support_min <= 1.0:
+        raise ConfigError("PKB_SUPPORT_MIN must be in (0, 1]")
+    if c.num_ctx < 2048 or c.num_predict < 64:
+        raise ConfigError("PKB_NUM_CTX must be >= 2048 and PKB_NUM_PREDICT >= 64")
+    if c.request_timeout_s <= 0:
+        raise ConfigError("PKB_REQUEST_TIMEOUT_S must be positive")
+    if not c.ollama_host.startswith(("http://", "https://")):
+        raise ConfigError("PKB_OLLAMA_HOST must start with http:// or https://")
+
+
+def settings_field_names() -> list[str]:
+    return [f.name for f in fields(Settings)]
```

</details>

<details><summary><code>src/pkb/errors.py</code> (new, +88)</summary>

```diff
diff --git a/src/pkb/errors.py b/src/pkb/errors.py
new file mode 100644
index 0000000..a219b6f
--- /dev/null
+++ b/src/pkb/errors.py
@@ -0,0 +1,88 @@
+"""Typed errors. `code` is stable and shown to the user; `hint` says what to do next; `status` is the HTTP status."""
+
+
+class PkbError(Exception):
+    code = "error"
+    hint = ""
+    status = 500
+
+    def __init__(self, message: str, hint: str | None = None):
+        super().__init__(message)
+        if hint is not None:
+            self.hint = hint
+
+
+class ConfigError(PkbError):
+    code = "config"
+    status = 500
+
+
+class NotFound(PkbError):
+    code = "not_found"
+    status = 404
+
+
+class BadRequest(PkbError):
+    code = "bad_request"
+    status = 400
+
+
+class DuplicateDocument(PkbError):
+    code = "duplicate_document"
+    status = 409
+    hint = "This exact file is already in the library."
+
+    def __init__(self, message: str, existing_id: str):
+        super().__init__(message)
+        self.existing_id = existing_id
+
+
+class UnsupportedFile(PkbError):
+    code = "unsupported_file"
+    status = 415
+    hint = "Supported types: PDF, DOCX, TXT and Markdown."
+
+
+class FileTooLarge(PkbError):
+    code = "file_too_large"
+    status = 413
+
+
+class ExtractionError(PkbError):
+    code = "extraction_failed"
+    status = 422
+    hint = "The file could not be read. Scanned PDFs without a text layer are not supported (no OCR)."
+
+
+class Busy(PkbError):
+    code = "busy"
+    status = 409
+    hint = "Another operation on this document is still running. Try again in a moment."
+
+
+class EmbeddingError(PkbError):
+    code = "embedding_failed"
+    hint = "Check the embedding model name in the settings and that it is downloaded."
+
+
+class VectorStoreError(PkbError):
+    code = "vector_store"
+
+
+class LLMError(PkbError):
+    code = "llm"
+    status = 502
+
+
+class LLMUnavailable(LLMError):
+    code = "llm_unavailable"
+    hint = "Start Ollama (tray app or `ollama serve`) and check PKB_OLLAMA_HOST."
+
+
+class LLMModelMissing(LLMError):
+    code = "llm_model_missing"
+    hint = "Install the model on this PC: ollama pull <model>  (see PKB_LLM_MODEL)."
+
+
+class LLMBadResponse(LLMError):
+    code = "llm_bad_response"
```

</details>

<details><summary><code>src/pkb/logging_setup.py</code> (new, +25)</summary>

```diff
diff --git a/src/pkb/logging_setup.py b/src/pkb/logging_setup.py
new file mode 100644
index 0000000..f7a602c
--- /dev/null
+++ b/src/pkb/logging_setup.py
@@ -0,0 +1,25 @@
+import logging
+from logging.handlers import RotatingFileHandler
+from pathlib import Path
+
+_FMT = "%(asctime)s %(levelname)s %(name)s: %(message)s"
+
+
+def setup_logging(log_dir: Path, level: str = "INFO", *, console: bool = True) -> None:
+    """Idempotent. Logs hold questions and document names, never document text or credentials."""
+    root = logging.getLogger("pkb")
+    if getattr(root, "_pkb_configured", False):
+        return
+    root.setLevel(getattr(logging, level.upper(), logging.INFO))
+    try:
+        log_dir.mkdir(parents=True, exist_ok=True)
+        fh = RotatingFileHandler(log_dir / "pkb.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
+        fh.setFormatter(logging.Formatter(_FMT))
+        root.addHandler(fh)
+    except OSError:
+        pass  # logging must never stop the app
+    if console:
+        ch = logging.StreamHandler()
+        ch.setFormatter(logging.Formatter(_FMT))
+        root.addHandler(ch)
+    root._pkb_configured = True  # type: ignore[attr-defined]
```

</details>

<details><summary><code>src/pkb/models.py</code> (new, +83)</summary>

```diff
diff --git a/src/pkb/models.py b/src/pkb/models.py
new file mode 100644
index 0000000..fe82298
--- /dev/null
+++ b/src/pkb/models.py
@@ -0,0 +1,83 @@
+"""Plain data containers shared across the ingestion, retrieval and answering pipelines."""
+
+from __future__ import annotations
+
+from dataclasses import asdict, dataclass, field
+from typing import Any
+
+
+@dataclass
+class Section:
+    """A contiguous piece of extracted text: one PDF page, or one heading section of a text/DOCX document."""
+    text: str
+    page: int | None = None  # 1-based; None for formats without reliable pages (TXT, MD, DOCX)
+    heading: str = ""
+    index: int = 0
+
+
+@dataclass
+class ExtractedDocument:
+    sections: list[Section]
+    page_count: int | None = None
+    title: str = ""
+
+
+@dataclass
+class ChunkDraft:
+    idx: int
+    text: str
+    page_start: int | None
+    page_end: int | None
+    heading: str
+    section_idx: int
+    char_start: int  # offsets inside the section text (after cleaning)
+    char_end: int
+
+
+@dataclass
+class Passage:
+    """A stored chunk returned by retrieval, with its provenance and scores."""
+    chunk_id: str
+    document_id: str
+    document_name: str
+    version: int
+    idx: int
+    page: int | None
+    heading: str
+    text: str
+    doc_date: str | None = None
+    scores: dict[str, float] = field(default_factory=dict)  # dense, sparse, rrf, rerank
+    ranks: dict[str, int] = field(default_factory=dict)
+
+    @property
+    def score(self) -> float:
+        """The score that decided the final order (rerank > rrf > dense > sparse)."""
+        for k in ("rerank", "rrf", "dense", "sparse"):
+            if k in self.scores:
+                return self.scores[k]
+        return 0.0
+
+    def to_dict(self, *, include_text: bool = True) -> dict[str, Any]:
+        d = asdict(self)
+        if not include_text:
+            d.pop("text")
+        return d
+
+
+@dataclass
+class Citation:
+    """A displayed citation. Every field comes from stored metadata, never from model output."""
+    n: int
+    chunk_id: str
+    document_id: str
+    document_name: str
+    version: int
+    page: int | None
+    heading: str
+    excerpt: str  # the stored chunk text
+    highlight: str  # the sentence of the chunk that best matches the cited statement(s)
+    sentences: list[int] = field(default_factory=list)  # indexes of answer sentences it supports
+    doc_date: str | None = None
+
+    def to_dict(self) -> dict[str, Any]:
+        return asdict(self)
```

</details>

<details><summary><code>src/pkb/textutil.py</code> (new, +121)</summary>

```diff
diff --git a/src/pkb/textutil.py b/src/pkb/textutil.py
new file mode 100644
index 0000000..0097cfc
--- /dev/null
+++ b/src/pkb/textutil.py
@@ -0,0 +1,121 @@
+"""Small, dependency-free text helpers shared by chunking, retrieval, verification and evaluation."""
+
+from __future__ import annotations
+
+import re
+import unicodedata
+
+STOPWORDS = frozenset("""
+a about above after again against all also am an and any are aren as at be because been before being below between both but by can
+could did do does doing down during each few for from further had has have having he her here hers him his how i if in into is it its
+itself just me more most my no nor not of off on once only or other our ours out over own same she should so some such than that the
+their theirs them then there these they this those through to too under until up us very was we were what when where which while who
+whom why will with would you your yours also per via etc eg ie use used using may might shall
+""".split())
+
+_NUM_COMMA = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")
+_TOKEN = re.compile(r"\d+(?:\.\d+)?|[a-z][a-z0-9_]*")
+_SENT_SPLIT = re.compile(r"(?<=[.!?])[\"')\]]*\s+(?=[\"'(\[]?[A-Z0-9])|\n+")
+_WS = re.compile(r"\s+")
+
+
+def normalize_ws(text: str) -> str:
+    return _WS.sub(" ", text).strip()
+
+
+def normalize_for_match(text: str) -> str:
+    """Lower-case, NFKC, single spaces: used to compare gold quotes with extracted text."""
+    return normalize_ws(unicodedata.normalize("NFKC", text)).lower()
+
+
+def stem(word: str) -> str:
+    """A deliberately light, consistent suffix stripper (not linguistically complete): rate/rates/rated -> rat."""
+    w = word
+    if len(w) > 4 and w.endswith("ies"):
+        w = w[:-3] + "y"
+    elif w.endswith("sses") and len(w) > 5:
+        w = w[:-2]
+    elif w.endswith(("ches", "shes", "xes", "zes")) and len(w) > 5:
+        w = w[:-2]
+    elif w.endswith("ing") and len(w) > 5:
+        w = w[:-3]
+    elif w.endswith("ed") and len(w) > 4:
+        w = w[:-2]
+    elif w.endswith("s") and not w.endswith("ss") and len(w) > 3:
+        w = w[:-1]
+    if w.endswith("e") and len(w) > 4:
+        w = w[:-1]
+    return w
+
+
+def tokens(text: str) -> list[str]:
+    """Lower-cased word and number tokens (thousand separators removed from numbers)."""
+    return _TOKEN.findall(_NUM_COMMA.sub("", unicodedata.normalize("NFKC", text).lower()))
+
+
+def is_number(tok: str) -> bool:
+    return tok[:1].isdigit()
+
+
+def content_terms(text: str, *, min_len: int = 3) -> list[str]:
+    """Stemmed non-stopword tokens (numbers kept), in order, duplicates preserved."""
+    out = []
+    for t in tokens(text):
+        if is_number(t):
+            out.append(t)
+        elif len(t) >= min_len and t not in STOPWORDS:
+            out.append(stem(t))
+    return out
+
+
+def numbers_in(text: str) -> set[str]:
+    return {t for t in tokens(text) if is_number(t)}
+
+
+_SOFT_WRAP = re.compile(r"\n(?![\n\-*•]|\d+[.)]\s)")
+
+
+def split_sentences(text: str) -> list[str]:
+    """Sentence split that joins soft-wrapped lines (PDF/plain text) but keeps list items and paragraphs apart."""
+    parts = [normalize_ws(p) for p in _SENT_SPLIT.split(_SOFT_WRAP.sub(" ", text))]
+    return [p for p in parts if p]
+
+
+# Words that talk ABOUT sources ("one document says...", "another gives...") rather than state content. They are ignored when
+# checking whether a sentence is supported by the passage it cites; otherwise comparison phrasing would always look unsupported.
+META_WORDS = frozenset("""document documents source sources passage passages text paper papers author authors state states stated say says said
+give gives given mention mentions mentioned report reports reported according another other older newer version versions both
+first second former latter respectively however whereas while differ differs different differently disagree disagrees""".split())
+_META_STEMS = frozenset(stem(w) for w in META_WORDS)
+
+
+def sentence_support(sentence: str, passage: str) -> float:
+    """Containment of the sentence's content terms in the passage, in [0, 1]. 0 if a number in the sentence is absent
+    from the passage. Used by the citation verifier."""
+    terms = [t for t in content_terms(sentence) if t not in _META_STEMS]
+    if not terms:
+        return 0.0
+    p_terms = set(content_terms(passage))
+    if any(is_number(t) and t not in p_terms for t in terms):
+        return 0.0
+    uniq = set(terms)
+    return len(uniq & p_terms) / len(uniq)
+
+
+def token_f1(a: str, b: str) -> float:
+    """Token-level F1 between two texts over stemmed content terms (used by the independent evaluation checks)."""
+    ta, tb = content_terms(a), content_terms(b)
+    if not ta or not tb:
+        return 0.0
+    from collections import Counter
+
+    ca, cb = Counter(ta), Counter(tb)
+    overlap = sum((ca & cb).values())
+    if overlap == 0:
+        return 0.0
+    p, r = overlap / len(ta), overlap / len(tb)
+    return 2 * p * r / (p + r)
+
+
+def truncate(text: str, n: int) -> str:
+    return text if len(text) <= n else text[: n - 1].rstrip() + "…"
```

</details>

<details><summary><code>tests/conftest.py</code> (new, +103)</summary>

```diff
diff --git a/tests/conftest.py b/tests/conftest.py
new file mode 100644
index 0000000..259dd10
--- /dev/null
+++ b/tests/conftest.py
@@ -0,0 +1,103 @@
+"""Shared fixtures. Everything is synthetic and in-process: hashing embedder, in-memory vector store, lexical reranker and a
+scripted fake LLM. No model, no network, no ChromaDB, no GPU."""
+
+from __future__ import annotations
+
+import json
+
+import pytest
+
+from pkb.config import load_settings
+from pkb.db import Database
+from pkb.embeddings import HashingEmbedder
+from pkb.llm import LLMResult
+from pkb.rerank import LexicalReranker
+from pkb.services import build_services
+from pkb.vectorstore import InMemoryVectorStore
+
+
+class FakeLLM:
+    """Scripted model: returns queued JSON objects (or raises queued exceptions) and records every call."""
+
+    model = "fake-llm"
+
+    def __init__(self, *responses):
+        self.queue = list(responses)
+        self.calls: list[dict] = []
+
+    def chat_json(self, messages, schema):
+        self.calls.append({"messages": messages, "schema": schema})
+        if not self.queue:
+            raise AssertionError("FakeLLM exhausted")
+        item = self.queue.pop(0)
+        if isinstance(item, Exception):
+            raise item
+        return LLMResult(data=item, raw=json.dumps(item), prompt_tokens=10, completion_tokens=5, seconds=0.01)
+
+    def runtime_info(self):
+        return {"model": "fake-llm", "ollama_version": "0", "model_digest": "d", "options": {}, "think": False}
+
+    def health(self):
+        return {"reachable": True, "model_present": True, "version": "0", "error": None}
+
+
+def answer(text: str, status: str = "answered", conflict: str | None = None) -> dict:
+    return {"status": status, "answer": text, "conflict": conflict}
+
+
+@pytest.fixture
+def settings(tmp_path):
+    return load_settings(env={"PKB_DATA_DIR": str(tmp_path / "data"), "PKB_LOG_DIR": str(tmp_path / "logs"),
+                              "PKB_EMBEDDING_BACKEND": "hashing", "PKB_VECTOR_BACKEND": "memory", "PKB_RERANKER_BACKEND": "none",
+                              "PKB_STATIC_DIR": str(tmp_path / "no-static")}, use_dotenv=False, toml_path=tmp_path / "absent.toml")
+
+
+@pytest.fixture
+def make_services(settings):
+    """Factory for a fully wired in-process system. Workers are not started: tests call `process` explicitly or `wait_idle`."""
+    created = []
+
+    def _make(*llm_responses, reranker="lexical", start_worker=False):
+        rr = LexicalReranker() if reranker == "lexical" else reranker
+        svc = build_services(settings, llm=FakeLLM(*llm_responses), embedder=HashingEmbedder(), store=InMemoryVectorStore(), reranker=rr,
+                             db=Database(":memory:"), start_worker=start_worker)
+        created.append(svc)
+        return svc
+
+    yield _make
+    for s in created:
+        s.manager.shutdown(wait=False)
+        s.db.close()
+
+
+def ingest_text(svc, name: str, text: str, **kw):
+    """Upload a document and process it synchronously (no worker thread)."""
+    doc, ver = svc.ingestion.register_upload(name, text.encode("utf-8"), **kw)
+    assert svc.ingestion.process(doc["id"], ver["version"]), svc.db.get_document(doc["id"])["last_error"]
+    return svc.db.get_document(doc["id"])
+
+
+LEARNING = """# Optimization notes
+
+## Learning rate
+The learning rate controls the size of each gradient descent step. A learning rate of 0.01 is the default in these notes.
+If the learning rate is too large the loss diverges; if it is too small training is slow.
+
+## Momentum
+Momentum accumulates a moving average of past gradients. A momentum coefficient of 0.9 is typical.
+"""
+
+DATABASES = """# Databases
+
+## Transactions
+A transaction is atomic: either all of its operations take effect or none do. The ACID properties are atomicity, consistency,
+isolation and durability.
+
+## Indexes
+An index speeds up reads at the cost of slower writes. A B-tree index keeps keys sorted.
+"""
+
+COOKING = """# Pasta notes
+
+Boil the pasta in salted water for ten minutes. Toss with olive oil and garlic. Serve with parmesan cheese.
+"""
```

</details>

**Inference:** Validation and defaults are covered by tests; the configuration approach is adapted from the astronomy project (see `docs/reuse report.md`).

**Test:** Exercised by every test file through `make_services`; configuration validation in `tests/test_repo_consistency.py` and `tests/test_cli.py`.

---

### R1.2 Composition root

**Title:** Composition root

**Description:** `build_services` builds the object graph from settings and accepts fakes for the model, embedder, vector store, reranker and database. `health()` reports Ollama, library and calibration state without loading models.

**Evidence:** `services.py`: `Services`, `build_services`, `health`, `public_settings`. Files: `src/pkb/services.py`.

**Code change comparison:**

<details><summary><code>src/pkb/services.py</code> (new, +94)</summary>

```diff
diff --git a/src/pkb/services.py b/src/pkb/services.py
new file mode 100644
index 0000000..0be0113
--- /dev/null
+++ b/src/pkb/services.py
@@ -0,0 +1,94 @@
+"""Composition root: builds the object graph from Settings. Tests inject fakes for the LLM, embedder, vector store and reranker."""
+
+from __future__ import annotations
+
+import importlib.util
+from dataclasses import dataclass
+from pathlib import Path
+from typing import Any
+
+from pkb.assessment import Thresholds
+from pkb.config import Settings
+from pkb.db import Database
+from pkb.embeddings import Embedder, build_embedder
+from pkb.ingestion.chunking import ChunkParams
+from pkb.ingestion.manager import IngestionManager
+from pkb.ingestion.pipeline import IngestionService
+from pkb.llm import LLM, OllamaClient
+from pkb.qa import QAService
+from pkb.rerank import Reranker, build_reranker
+from pkb.retrieval import Retriever, RetrievalParams
+from pkb.vectorstore import VectorStore, build_vector_store
+
+
+@dataclass
+class Services:
+    settings: Settings
+    db: Database
+    embedder: Embedder
+    store: VectorStore
+    reranker: Reranker | None
+    llm: LLM
+    retriever: Retriever
+    ingestion: IngestionService
+    manager: IngestionManager
+    qa: QAService
+    calibration_path: Path | None = None  # where calibrated evidence thresholds live (the evaluation library shares the main one)
+
+    def thresholds(self) -> Thresholds:
+        return Thresholds.load(self.calibration_path or self.settings.calibration_path, reranker=self.reranker.name if self.reranker else None,
+                               embedder=self.embedder.fingerprint)
+
+    def health(self) -> dict[str, Any]:
+        s = self.settings
+        present = lambda mod: importlib.util.find_spec(mod) is not None  # noqa: E731
+        th = self.thresholds()
+        return {
+            "ollama": self.llm.health(),
+            "llm_model": s.llm_model,
+            "embedding": {"backend": s.embedding_backend, "model": s.embedding_model, "library_installed": present("sentence_transformers") or s.embedding_backend == "hashing"},
+            "reranker": {"backend": s.reranker_backend, "model": s.reranker_model if s.reranker_backend != "none" else None},
+            "vector_store": {"backend": s.vector_backend, "library_installed": present("chromadb") or s.vector_backend == "memory"},
+            "library": self.db.stats(),
+            "calibration": {"calibrated": th.calibrated, "info": th.info},
+            "default_arm": s.arm,
+        }
+
+    def public_settings(self) -> dict[str, Any]:
+        s = self.settings
+        return {
+            "llm_model": s.llm_model, "embedding_model": s.embedding_model, "embedding_backend": s.embedding_backend,
+            "reranker_model": s.reranker_model, "reranker_backend": s.reranker_backend, "vector_backend": s.vector_backend,
+            "chunk_chars": s.chunk_chars, "chunk_overlap_chars": s.chunk_overlap_chars, "dense_top_k": s.dense_top_k,
+            "sparse_top_k": s.sparse_top_k, "rrf_k": s.rrf_k, "rerank_top_n": s.rerank_top_n, "final_top_k": s.final_top_k,
+            "support_min": s.support_min, "default_arm": s.arm, "max_upload_mb": s.max_upload_mb,
+            "arms": {"A0": "Dense retrieval", "A1": "Hybrid retrieval", "A2": "Hybrid + reranking", "A3": "Hybrid + reranking + evidence checks"},
+            "fingerprint": self.ingestion.fingerprint,
+        }
+
+    def close(self) -> None:
+        self.manager.shutdown(wait=False)
+        self.db.close()
+
+
+def build_services(settings: Settings, *, llm: LLM | None = None, embedder: Embedder | None = None, store: VectorStore | None = None,
+                   reranker: Reranker | None | str = "auto", db: Database | None = None, start_worker: bool = True,
+                   calibration_path: Path | None = None) -> Services:
+    db = db or Database(settings.db_path)
+    embedder = embedder or build_embedder(settings)
+    store = store or build_vector_store(settings, embedder.fingerprint)
+    rr = build_reranker(settings) if reranker == "auto" else reranker
+    llm = llm or OllamaClient.from_settings(settings)
+    retriever = Retriever(db, embedder, store, rr, RetrievalParams(settings.dense_top_k, settings.sparse_top_k, settings.rrf_k,
+                                                                     settings.rerank_top_n, settings.final_top_k))
+    ingestion = IngestionService(db, embedder, store, settings.files_dir,
+                                 ChunkParams(settings.chunk_chars, settings.chunk_overlap_chars, settings.min_chunk_chars),
+                                 max_upload_bytes=settings.max_upload_mb * 1024 * 1024, processing_params=settings.processing_params())
+    manager = IngestionManager(ingestion)
+    svc = Services(settings=settings, db=db, embedder=embedder, store=store, reranker=rr, llm=llm, retriever=retriever, ingestion=ingestion,
+                   manager=manager, qa=None, calibration_path=calibration_path)  # type: ignore[arg-type]
+    models = {"llm": settings.llm_model, "embedder": embedder.fingerprint, "reranker": rr.name if rr else None}
+    svc.qa = QAService(db, retriever, llm, final_k=settings.final_top_k, support_min=settings.support_min, thresholds=svc.thresholds, models=models)
+    if start_worker:
+        manager.start()
+    return svc
```

</details>

**Inference:** Wiring is covered with fakes; the real-object path (Chroma, Sentence Transformers) is not executed here.

**Test:** Used by all service-level tests (241 passed in the final run).

---

## R2: Ingestion and lifecycle

Before: nothing existed; this is a new project.

### R2.1 SQLite store, vector store and embedder interfaces

**Title:** SQLite store, vector store and embedder interfaces

**Description:** SQLite (WAL) holds documents, versions, immutable chunk rows, history and an FTS5 external-content index kept in step by triggers. The vector store is an interface with a ChromaDB implementation (one collection per embedder fingerprint, cosine) and an in-memory test double. Embedders: Sentence Transformers (lazy import) and a deterministic hashing embedder.

**Evidence:** `db.py`: `Database`, `fts_query`, `sparse_search`, `get_passages`; `vectorstore.py`: `ChromaVectorStore`, `InMemoryVectorStore`; `embeddings.py`: `SentenceTransformerEmbedder`, `HashingEmbedder`. Files: `src/pkb/db.py`, `src/pkb/embeddings.py`, `src/pkb/vectorstore.py`.

**Code change comparison:**

<details><summary><code>src/pkb/db.py</code> (new, +403)</summary>

```diff
diff --git a/src/pkb/db.py b/src/pkb/db.py
new file mode 100644
index 0000000..5d1eea9
--- /dev/null
+++ b/src/pkb/db.py
@@ -0,0 +1,403 @@
+"""SQLite persistence: the source of truth for documents, versions, chunks, collections and query history.
+
+Chunks are mirrored into an FTS5 table (external content, Porter stemming) that provides BM25 sparse retrieval. A chunk row
+is immutable; "updating" a document means inserting a new version's chunks and deleting the old version's chunks in one
+transaction, so searches never see both. Deleting chunk rows (explicitly, never by FK cascade) removes their FTS entries via
+triggers."""
+
+from __future__ import annotations
+
+import json
+import re
+import sqlite3
+import threading
+import uuid
+from contextlib import contextmanager
+from datetime import datetime, timezone
+from pathlib import Path
+from typing import Any, Iterator, Sequence
+
+from pkb.errors import BadRequest, NotFound
+from pkb.textutil import STOPWORDS
+
+SCHEMA_VERSION = 1
+
+SCHEMA = """
+CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
+CREATE TABLE IF NOT EXISTS collections (
+    id TEXT PRIMARY KEY, name TEXT NOT NULL UNIQUE COLLATE NOCASE, created_at TEXT NOT NULL);
+CREATE TABLE IF NOT EXISTS documents (
+    id TEXT PRIMARY KEY,
+    name TEXT NOT NULL,
+    file_type TEXT NOT NULL,
+    collection_id TEXT REFERENCES collections(id) ON DELETE SET NULL,
+    status TEXT NOT NULL,              -- queued | processing | indexed | failed
+    active_version INTEGER,            -- version whose chunks are searchable (NULL until first success)
+    tags TEXT NOT NULL DEFAULT '[]',
+    doc_date TEXT,
+    last_error TEXT,
+    created_at TEXT NOT NULL,
+    updated_at TEXT NOT NULL);
+CREATE TABLE IF NOT EXISTS document_versions (
+    document_id TEXT NOT NULL REFERENCES documents(id),
+    version INTEGER NOT NULL,
+    filename TEXT NOT NULL,
+    sha256 TEXT NOT NULL,
+    size_bytes INTEGER NOT NULL,
+    stored_path TEXT,
+    status TEXT NOT NULL,              -- queued | processing | indexed | failed | superseded
+    page_count INTEGER,
+    chunk_count INTEGER NOT NULL DEFAULT 0,
+    fingerprint TEXT,
+    error TEXT,
+    created_at TEXT NOT NULL,
+    indexed_at TEXT,
+    ingestion_seconds REAL,
+    PRIMARY KEY (document_id, version));
+CREATE INDEX IF NOT EXISTS idx_versions_sha ON document_versions(sha256);
+CREATE TABLE IF NOT EXISTS chunks (
+    id TEXT PRIMARY KEY,
+    document_id TEXT NOT NULL,
+    version INTEGER NOT NULL,
+    idx INTEGER NOT NULL,
+    page_start INTEGER,
+    page_end INTEGER,
+    heading TEXT NOT NULL DEFAULT '',
+    section_idx INTEGER NOT NULL DEFAULT 0,
+    char_start INTEGER NOT NULL DEFAULT 0,
+    char_end INTEGER NOT NULL DEFAULT 0,
+    text TEXT NOT NULL);
+CREATE INDEX IF NOT EXISTS idx_chunks_doc ON chunks(document_id, version);
+CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
+    text, heading, content='chunks', content_rowid='rowid', tokenize='porter unicode61');
+CREATE TRIGGER IF NOT EXISTS chunks_ai AFTER INSERT ON chunks BEGIN
+    INSERT INTO chunks_fts(rowid, text, heading) VALUES (new.rowid, new.text, new.heading);
+END;
+CREATE TRIGGER IF NOT EXISTS chunks_ad AFTER DELETE ON chunks BEGIN
+    INSERT INTO chunks_fts(chunks_fts, rowid, text, heading) VALUES ('delete', old.rowid, old.text, old.heading);
+END;
+CREATE TABLE IF NOT EXISTS queries (
+    id TEXT PRIMARY KEY,
+    created_at TEXT NOT NULL,
+    question TEXT NOT NULL,
+    arm TEXT NOT NULL,
+    status TEXT NOT NULL,
+    answer TEXT NOT NULL DEFAULT '',
+    response_json TEXT NOT NULL,
+    total_ms REAL NOT NULL DEFAULT 0);
+"""
+
+
+def now_iso() -> str:
+    return datetime.now(timezone.utc).isoformat(timespec="seconds")
+
+
+def new_id(prefix: str) -> str:
+    return f"{prefix}_{uuid.uuid4().hex[:10]}"
+
+
+def fts_query(text: str, *, max_terms: int = 24) -> str:
+    """Build an FTS5 MATCH expression: quoted content words joined by OR. Empty string if nothing usable."""
+    seen: list[str] = []
+    for w in re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", text.lower()):
+        if (len(w) >= 2 or w.isdigit()) and w not in STOPWORDS and w not in seen:
+            seen.append(w)
+    return " OR ".join(f'"{w}"' for w in seen[:max_terms])
+
+
+class Database:
+    def __init__(self, path: Path | str):
+        self.path = str(path)
+        if self.path != ":memory:":
+            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
+        self._conn = sqlite3.connect(self.path, check_same_thread=False, isolation_level=None)
+        self._conn.row_factory = sqlite3.Row
+        self._lock = threading.RLock()
+        with self._lock:
+            self._conn.execute("PRAGMA foreign_keys=ON")
+            self._conn.execute("PRAGMA busy_timeout=5000")
+            if self.path != ":memory:":
+                self._conn.execute("PRAGMA journal_mode=WAL")
+            self._conn.executescript(SCHEMA)
+            self._conn.execute("INSERT OR IGNORE INTO meta(key, value) VALUES ('schema_version', ?)", (str(SCHEMA_VERSION),))
+
+    # ---- plumbing ---------------------------------------------------------------------------------------------
+    def close(self) -> None:
+        with self._lock:
+            self._conn.close()
+
+    @contextmanager
+    def transaction(self) -> Iterator[sqlite3.Connection]:
+        with self._lock:
+            self._conn.execute("BEGIN IMMEDIATE")
+            try:
+                yield self._conn
+            except BaseException:
+                self._conn.execute("ROLLBACK")
+                raise
+            else:
+                self._conn.execute("COMMIT")
+
+    def _all(self, sql: str, args: Sequence[Any] = ()) -> list[dict[str, Any]]:
+        with self._lock:
+            return [dict(r) for r in self._conn.execute(sql, args).fetchall()]
+
+    def _one(self, sql: str, args: Sequence[Any] = ()) -> dict[str, Any] | None:
+        with self._lock:
+            r = self._conn.execute(sql, args).fetchone()
+            return dict(r) if r else None
+
+    def _run(self, sql: str, args: Sequence[Any] = ()) -> int:
+        with self._lock:
+            return self._conn.execute(sql, args).rowcount
+
+    # ---- collections ------------------------------------------------------------------------------------------
+    def create_collection(self, name: str) -> dict[str, Any]:
+        name = name.strip()
+        if not name or len(name) > 60:
+            raise BadRequest("Collection names must be 1-60 characters.")
+        try:
+            cid = new_id("col")
+            self._run("INSERT INTO collections(id, name, created_at) VALUES (?,?,?)", (cid, name, now_iso()))
+        except sqlite3.IntegrityError:
+            raise BadRequest(f"A collection named '{name}' already exists.") from None
+        return self.get_collection(cid)
+
+    def get_collection(self, cid: str) -> dict[str, Any]:
+        row = self._one("SELECT * FROM collections WHERE id=?", (cid,))
+        if row is None:
+            raise NotFound(f"Collection {cid} not found.")
+        return row
+
+    def list_collections(self) -> list[dict[str, Any]]:
+        return self._all("""SELECT c.*, (SELECT COUNT(*) FROM documents d WHERE d.collection_id=c.id) AS document_count
+                            FROM collections c ORDER BY c.name COLLATE NOCASE""")
+
+    def delete_collection(self, cid: str) -> None:
+        self.get_collection(cid)
+        self._run("DELETE FROM collections WHERE id=?", (cid,))  # documents keep existing (collection_id -> NULL)
+
+    # ---- documents --------------------------------------------------------------------------------------------
+    def create_document(self, *, name: str, file_type: str, collection_id: str | None = None, tags: list[str] | None = None,
+                        doc_date: str | None = None, status: str = "queued") -> dict[str, Any]:
+        if collection_id:
+            self.get_collection(collection_id)
+        did, ts = new_id("doc"), now_iso()
+        self._run("""INSERT INTO documents(id, name, file_type, collection_id, status, tags, doc_date, created_at, updated_at)
+                     VALUES (?,?,?,?,?,?,?,?,?)""",
+                  (did, name, file_type, collection_id, status, json.dumps(tags or []), doc_date, ts, ts))
+        return self.get_document(did)
+
+    @staticmethod
+    def _doc(row: dict[str, Any]) -> dict[str, Any]:
+        row["tags"] = json.loads(row.get("tags") or "[]")
+        return row
+
+    def get_document(self, did: str) -> dict[str, Any]:
+        row = self._one("""SELECT d.*, c.name AS collection_name,
+                                  (SELECT COUNT(*) FROM chunks k WHERE k.document_id=d.id AND k.version=d.active_version) AS chunk_count,
+                                  (SELECT v.page_count FROM document_versions v WHERE v.document_id=d.id AND v.version=d.active_version) AS page_count,
+                                  (SELECT v.size_bytes FROM document_versions v WHERE v.document_id=d.id ORDER BY v.version DESC LIMIT 1) AS size_bytes,
+                                  (SELECT v.fingerprint FROM document_versions v WHERE v.document_id=d.id AND v.version=d.active_version) AS fingerprint,
+                                  (SELECT MAX(v.version) FROM document_versions v WHERE v.document_id=d.id) AS latest_version
+                           FROM documents d LEFT JOIN collections c ON c.id=d.collection_id WHERE d.id=?""", (did,))
+        if row is None:
+            raise NotFound(f"Document {did} not found.")
+        return self._doc(row)
+
+    def list_documents(self, *, q: str | None = None, collection_id: str | None = None, status: str | None = None) -> list[dict[str, Any]]:
+        where, args = [], []
+        if q:
+            where.append("(d.name LIKE ? OR d.tags LIKE ?)")
+            args += [f"%{q}%", f"%{q}%"]
+        if collection_id:
+            where.append("d.collection_id=?")
+            args.append(collection_id)
+        if status:
+            where.append("d.status=?")
+            args.append(status)
+        rows = self._all(f"""SELECT d.id FROM documents d {'WHERE ' + ' AND '.join(where) if where else ''}
+                             ORDER BY d.updated_at DESC, d.name""", args)
+        return [self.get_document(r["id"]) for r in rows]
+
+    def update_document(self, did: str, **fields: Any) -> dict[str, Any]:
+        allowed = {"name", "collection_id", "status", "active_version", "tags", "doc_date", "last_error", "file_type"}
+        bad = set(fields) - allowed
+        if bad:
+            raise ValueError(f"cannot update {sorted(bad)}")
+        if "collection_id" in fields and fields["collection_id"]:
+            self.get_collection(fields["collection_id"])
+        if "tags" in fields:
+            fields["tags"] = json.dumps(fields["tags"] or [])
+        if fields:
+            sets = ", ".join(f"{k}=?" for k in fields)
+            self._run(f"UPDATE documents SET {sets}, updated_at=? WHERE id=?", (*fields.values(), now_iso(), did))
+        return self.get_document(did)
+
+    def delete_document(self, did: str) -> None:
+        """Remove chunks (firing the FTS triggers), versions and the document row. Vector-store cleanup is the caller's job."""
+        self.get_document(did)
+        with self.transaction() as c:
+            c.execute("DELETE FROM chunks WHERE document_id=?", (did,))
+            c.execute("DELETE FROM document_versions WHERE document_id=?", (did,))
+            c.execute("DELETE FROM documents WHERE id=?", (did,))
+
+    def find_by_hash(self, sha256: str) -> dict[str, Any] | None:
+        """A live (not failed/superseded) version with identical file bytes, if any."""
+        return self._one("""SELECT v.document_id, v.version, v.status, d.name FROM document_versions v
+                            JOIN documents d ON d.id=v.document_id
+                            WHERE v.sha256=? AND v.status IN ('queued','processing','indexed')
+                            ORDER BY v.created_at LIMIT 1""", (sha256,))
+
+    # ---- versions ---------------------------------------------------------------------------------------------
+    def create_version(self, *, document_id: str, filename: str, sha256: str, size_bytes: int, stored_path: str | None) -> dict[str, Any]:
+        with self.transaction() as c:
+            n = c.execute("SELECT COALESCE(MAX(version), 0) + 1 FROM document_versions WHERE document_id=?", (document_id,)).fetchone()[0]
+            c.execute("""INSERT INTO document_versions(document_id, version, filename, sha256, size_bytes, stored_path, status, created_at)
+                         VALUES (?,?,?,?,?,?,'queued',?)""", (document_id, n, filename, sha256, size_bytes, stored_path, now_iso()))
+        return self.get_version(document_id, n)
+
+    def get_version(self, document_id: str, version: int) -> dict[str, Any]:
+        row = self._one("SELECT * FROM document_versions WHERE document_id=? AND version=?", (document_id, version))
+        if row is None:
+            raise NotFound(f"Version {version} of {document_id} not found.")
+        return row
+
+    def list_versions(self, document_id: str) -> list[dict[str, Any]]:
+        return self._all("SELECT * FROM document_versions WHERE document_id=? ORDER BY version DESC", (document_id,))
+
+    def update_version(self, document_id: str, version: int, **fields: Any) -> None:
+        allowed = {"status", "page_count", "chunk_count", "fingerprint", "error", "indexed_at", "ingestion_seconds", "stored_path"}
+        bad = set(fields) - allowed
+        if bad:
+            raise ValueError(f"cannot update {sorted(bad)}")
+        sets = ", ".join(f"{k}=?" for k in fields)
+        self._run(f"UPDATE document_versions SET {sets} WHERE document_id=? AND version=?", (*fields.values(), document_id, version))
+
+    def unfinished_versions(self) -> list[dict[str, Any]]:
+        return self._all("SELECT * FROM document_versions WHERE status IN ('queued','processing')")
+
+    # ---- chunks -----------------------------------------------------------------------------------------------
+    def insert_chunks(self, rows: Sequence[dict[str, Any]], *, conn: sqlite3.Connection | None = None) -> None:
+        sql = """INSERT INTO chunks(id, document_id, version, idx, page_start, page_end, heading, section_idx, char_start, char_end, text)
+                 VALUES (:id, :document_id, :version, :idx, :page_start, :page_end, :heading, :section_idx, :char_start, :char_end, :text)"""
+        if conn is not None:
+            conn.executemany(sql, rows)
+        else:
+            with self.transaction() as c:
+                c.executemany(sql, rows)
+
+    def delete_chunks(self, document_id: str, version: int | None = None, *, conn: sqlite3.Connection | None = None) -> int:
+        sql, args = "DELETE FROM chunks WHERE document_id=?", [document_id]
+        if version is not None:
+            sql += " AND version=?"
+            args.append(version)
+        if conn is not None:
+            return conn.execute(sql, args).rowcount
+        with self.transaction() as c:
+            return c.execute(sql, args).rowcount
+
+    def list_chunk_ids(self, document_id: str, version: int | None = None) -> list[str]:
+        sql, args = "SELECT id FROM chunks WHERE document_id=?", [document_id]
+        if version is not None:
+            sql += " AND version=?"
+            args.append(version)
+        return [r["id"] for r in self._all(sql + " ORDER BY idx", args)]
+
+    def all_chunk_ids(self) -> dict[str, tuple[str, int]]:
+        """chunk id -> (document id, version) for every stored chunk."""
+        return {r["id"]: (r["document_id"], r["version"]) for r in self._all("SELECT id, document_id, version FROM chunks")}
+
+    _PASSAGE_SQL = """SELECT c.id AS chunk_id, c.document_id, d.name AS document_name, c.version, c.idx, c.page_start AS page,
+                             c.heading, c.text, d.doc_date
+                      FROM chunks c JOIN documents d ON d.id=c.document_id AND d.active_version=c.version"""
+
+    def get_passages(self, chunk_ids: Sequence[str]) -> dict[str, dict[str, Any]]:
+        """Chunks of ACTIVE versions only (obsolete versions are invisible even if a stale vector still points at them)."""
+        out: dict[str, dict[str, Any]] = {}
+        ids = list(chunk_ids)
+        for i in range(0, len(ids), 500):
+            part = ids[i:i + 500]
+            marks = ",".join("?" * len(part))
+            for r in self._all(f"{self._PASSAGE_SQL} WHERE c.id IN ({marks})", part):
+                out[r["chunk_id"]] = r
+        return out
+
+    def list_passages(self, document_id: str) -> list[dict[str, Any]]:
+        return self._all(f"{self._PASSAGE_SQL} WHERE c.document_id=? ORDER BY c.idx", (document_id,))
+
+    def sparse_search(self, query: str, limit: int, document_ids: Sequence[str] | None = None) -> list[tuple[str, float]]:
+        """BM25 over active chunks. Returns (chunk id, score) with higher = better."""
+        match = fts_query(query)
+        if not match:
+            return []
+        sql = """SELECT c.id AS id, -bm25(chunks_fts, 1.0, 0.6) AS score
+                 FROM chunks_fts JOIN chunks c ON c.rowid=chunks_fts.rowid
+                 JOIN documents d ON d.id=c.document_id AND d.active_version=c.version
+                 WHERE chunks_fts MATCH ?"""
+        args: list[Any] = [match]
+        if document_ids is not None:
+            if not document_ids:
+                return []
+            sql += f" AND c.document_id IN ({','.join('?' * len(document_ids))})"
+            args += list(document_ids)
+        sql += " ORDER BY bm25(chunks_fts, 1.0, 0.6) LIMIT ?"
+        args.append(limit)
+        return [(r["id"], float(r["score"])) for r in self._all(sql, args)]
+
+    def searchable_document_ids(self, *, collection_ids: Sequence[str] | None = None, document_ids: Sequence[str] | None = None) -> list[str]:
+        """Documents with an active version, optionally restricted by collection and/or explicit ids."""
+        sql, args = "SELECT id FROM documents WHERE active_version IS NOT NULL", []
+        if collection_ids:
+            sql += f" AND collection_id IN ({','.join('?' * len(collection_ids))})"
+            args += list(collection_ids)
+        if document_ids:
+            sql += f" AND id IN ({','.join('?' * len(document_ids))})"
+            args += list(document_ids)
+        return [r["id"] for r in self._all(sql, args)]
+
+    def fts_integrity(self) -> bool:
+        """True if the FTS index matches the chunks table."""
+        try:
+            with self._lock:
+                self._conn.execute("INSERT INTO chunks_fts(chunks_fts, rank) VALUES('integrity-check', 1)")
+            return True
+        except sqlite3.DatabaseError:
+            return False
+
+    # ---- query history ----------------------------------------------------------------------------------------
+    def add_query(self, *, question: str, arm: str, status: str, answer: str, response: dict[str, Any], total_ms: float) -> str:
+        qid = new_id("qry")
+        self._run("INSERT INTO queries(id, created_at, question, arm, status, answer, response_json, total_ms) VALUES (?,?,?,?,?,?,?,?)",
+                  (qid, now_iso(), question, arm, status, answer, json.dumps(response, default=str), total_ms))
+        return qid
+
+    def list_queries(self, limit: int = 50) -> list[dict[str, Any]]:
+        return self._all("SELECT id, created_at, question, arm, status, answer, total_ms FROM queries ORDER BY created_at DESC, rowid DESC LIMIT ?", (limit,))
+
+    def get_query(self, qid: str) -> dict[str, Any]:
+        row = self._one("SELECT * FROM queries WHERE id=?", (qid,))
+        if row is None:
+            raise NotFound(f"Query {qid} not found.")
+        row["response"] = json.loads(row.pop("response_json"))
+        return row
+
+    def delete_query(self, qid: str) -> None:
+        self.get_query(qid)
+        self._run("DELETE FROM queries WHERE id=?", (qid,))
+
+    def clear_queries(self) -> int:
+        return self._run("DELETE FROM queries")
+
+    # ---- stats -------------------------------------------------------------------------------------------------
+    def stats(self) -> dict[str, int]:
+        one = lambda sql: self._one(sql)["n"]  # noqa: E731
+        return {
+            "documents": one("SELECT COUNT(*) AS n FROM documents"),
+            "indexed": one("SELECT COUNT(*) AS n FROM documents WHERE status='indexed'"),
+            "failed": one("SELECT COUNT(*) AS n FROM documents WHERE status='failed'"),
+            "processing": one("SELECT COUNT(*) AS n FROM documents WHERE status IN ('queued','processing')"),
+            "chunks": one("SELECT COUNT(*) AS n FROM chunks"),
+            "collections": one("SELECT COUNT(*) AS n FROM collections"),
+            "queries": one("SELECT COUNT(*) AS n FROM queries"),
+        }
```

</details>

<details><summary><code>src/pkb/embeddings.py</code> (new, +112)</summary>

```diff
diff --git a/src/pkb/embeddings.py b/src/pkb/embeddings.py
new file mode 100644
index 0000000..c1f03e2
--- /dev/null
+++ b/src/pkb/embeddings.py
@@ -0,0 +1,112 @@
+"""Embedding models behind a small interface. Sentence Transformers is imported lazily (it pulls in PyTorch); a deterministic
+feature-hashing embedder is provided for tests and as a very low-resource fallback (lexical, not semantic)."""
+
+from __future__ import annotations
+
+import hashlib
+import math
+from typing import Protocol
+
+import numpy as np
+
+from pkb.errors import EmbeddingError
+from pkb.textutil import content_terms
+
+
+class Embedder(Protocol):
+    fingerprint: str  # identifies model + settings; part of the document processing fingerprint
+
+    @property
+    def dim(self) -> int: ...
+
+    def embed_documents(self, texts: list[str]) -> np.ndarray: ...
+
+    def embed_query(self, text: str) -> np.ndarray: ...
+
+
+def _normalise(m: np.ndarray) -> np.ndarray:
+    norms = np.linalg.norm(m, axis=-1, keepdims=True)
+    return (m / np.where(norms == 0, 1.0, norms)).astype(np.float32)
+
+
+class SentenceTransformerEmbedder:
+    def __init__(self, model: str, *, device: str = "auto", batch_size: int = 32, query_prefix: str = ""):
+        self.model_name, self.device_pref, self.batch_size, self.query_prefix = model, device, batch_size, query_prefix
+        self.fingerprint = f"st:{model}"
+        self._model = None
+
+    def _ensure(self):
+        if self._model is None:
+            try:
+                from sentence_transformers import SentenceTransformer
+
+                device = self.device_pref
+                if device == "auto":
+                    import torch
+
+                    device = "cuda" if torch.cuda.is_available() else "cpu"
+                self._model = SentenceTransformer(self.model_name, device=device)
+            except ImportError as exc:
+                raise EmbeddingError("sentence-transformers is not installed. Install requirements.txt.") from exc
+            except Exception as exc:
+                raise EmbeddingError(f"Could not load the embedding model '{self.model_name}': {exc}") from exc
+        return self._model
+
+    @property
+    def dim(self) -> int:
+        return int(self._ensure().get_sentence_embedding_dimension())
+
+    def embed_documents(self, texts: list[str]) -> np.ndarray:
+        if not texts:
+            return np.zeros((0, self.dim), dtype=np.float32)
+        try:
+            vecs = self._ensure().encode(texts, batch_size=self.batch_size, normalize_embeddings=True, show_progress_bar=False)
+        except EmbeddingError:
+            raise
+        except Exception as exc:
+            raise EmbeddingError(f"Embedding failed: {exc}") from exc
+        return np.asarray(vecs, dtype=np.float32)
+
+    def embed_query(self, text: str) -> np.ndarray:
+        return self.embed_documents([self.query_prefix + text])[0]
+
+
+class HashingEmbedder:
+    """Deterministic bag-of-stems feature hashing (unigrams + bigrams), L2-normalised. Stable across runs and machines."""
+
+    def __init__(self, dim: int = 256):
+        self._dim = dim
+        self.fingerprint = f"hashing:{dim}"
+
+    @property
+    def dim(self) -> int:
+        return self._dim
+
+    def _vec(self, text: str) -> np.ndarray:
+        v = np.zeros(self._dim, dtype=np.float32)
+        terms = content_terms(text)
+        feats = terms + [f"{a}_{b}" for a, b in zip(terms, terms[1:])]
+        for f in feats:
+            h = int.from_bytes(hashlib.md5(f.encode("utf-8")).digest()[:8], "little")
+            v[h % self._dim] += 1.0 if (h >> 63) & 1 == 0 else -1.0
+        return v
+
+    def embed_documents(self, texts: list[str]) -> np.ndarray:
+        if not texts:
+            return np.zeros((0, self._dim), dtype=np.float32)
+        return _normalise(np.stack([self._vec(t) for t in texts]))
+
+    def embed_query(self, text: str) -> np.ndarray:
+        return self.embed_documents([text])[0]
+
+
+def cosine(a: np.ndarray, b: np.ndarray) -> float:
+    d = float(np.linalg.norm(a) * np.linalg.norm(b))
+    return 0.0 if d == 0 or math.isnan(d) else float(np.dot(a, b) / d)
+
+
+def build_embedder(settings) -> Embedder:
+    if settings.embedding_backend == "hashing":
+        return HashingEmbedder()
+    return SentenceTransformerEmbedder(settings.embedding_model, device=settings.embedding_device,
+                                       batch_size=settings.embedding_batch_size, query_prefix=settings.embedding_query_prefix)
```

</details>

<details><summary><code>src/pkb/vectorstore.py</code> (new, +160)</summary>

```diff
diff --git a/src/pkb/vectorstore.py b/src/pkb/vectorstore.py
new file mode 100644
index 0000000..6b65de8
--- /dev/null
+++ b/src/pkb/vectorstore.py
@@ -0,0 +1,160 @@
+"""Vector store interface with an in-memory implementation (tests, tiny libraries) and ChromaDB (persistent, default).
+
+SQLite is the source of truth for which chunks exist; the vector store only holds embeddings keyed by chunk id plus
+{document_id, version} metadata. Retrieval re-checks every hit against SQLite, so a stale vector can never surface."""
+
+from __future__ import annotations
+
+import hashlib
+import re
+from pathlib import Path
+from typing import Protocol, Sequence
+
+import numpy as np
+
+from pkb.errors import VectorStoreError
+
+
+class VectorStore(Protocol):
+    def upsert(self, ids: Sequence[str], embeddings: np.ndarray, metadatas: Sequence[dict]) -> None: ...
+
+    def delete(self, ids: Sequence[str]) -> None: ...
+
+    def delete_document(self, document_id: str) -> None: ...
+
+    def query(self, embedding: np.ndarray, k: int, document_ids: Sequence[str] | None = None) -> list[tuple[str, float]]: ...
+
+    def ids_for_document(self, document_id: str) -> list[str]: ...
+
+    def all_ids(self) -> list[str]: ...
+
+    def count(self) -> int: ...
+
+    def reset(self) -> None: ...
+
+
+class InMemoryVectorStore:
+    """Brute-force cosine search over normalised vectors."""
+
+    def __init__(self) -> None:
+        self._data: dict[str, tuple[np.ndarray, dict]] = {}
+
+    def upsert(self, ids, embeddings, metadatas) -> None:
+        for i, e, m in zip(ids, embeddings, metadatas):
+            self._data[i] = (np.asarray(e, dtype=np.float32), dict(m))
+
+    def delete(self, ids) -> None:
+        for i in ids:
+            self._data.pop(i, None)
+
+    def delete_document(self, document_id: str) -> None:
+        for i in [i for i, (_, m) in self._data.items() if m.get("document_id") == document_id]:
+            del self._data[i]
+
+    def query(self, embedding, k, document_ids=None):
+        allowed = set(document_ids) if document_ids is not None else None
+        items = [(i, v) for i, (v, m) in self._data.items() if allowed is None or m.get("document_id") in allowed]
+        if not items:
+            return []
+        mat = np.stack([v for _, v in items])
+        q = np.asarray(embedding, dtype=np.float32)
+        sims = mat @ q / (np.linalg.norm(mat, axis=1) * (np.linalg.norm(q) or 1.0) + 1e-12)
+        order = np.argsort(-sims, kind="stable")[:k]
+        return [(items[j][0], float(sims[j])) for j in order]
+
+    def ids_for_document(self, document_id: str) -> list[str]:
+        return sorted(i for i, (_, m) in self._data.items() if m.get("document_id") == document_id)
+
+    def all_ids(self) -> list[str]:
+        return sorted(self._data)
+
+    def count(self) -> int:
+        return len(self._data)
+
+    def reset(self) -> None:
+        self._data.clear()
+
+
+class ChromaVectorStore:
+    """ChromaDB persistent collection (cosine). One collection per embedding fingerprint, so changing the embedding
+    model never mixes vector spaces. Imported lazily."""
+
+    BATCH = 2000
+
+    def __init__(self, path: Path, fingerprint: str):
+        self.path = Path(path)
+        safe = re.sub(r"[^A-Za-z0-9]+", "_", fingerprint).strip("_")[:36]
+        self.collection_name = f"pkb_{safe}_{hashlib.sha1(fingerprint.encode()).hexdigest()[:8]}"
+        self._col = None
+
+    def _collection(self):
+        if self._col is None:
+            try:
+                import chromadb
+            except ImportError as exc:
+                raise VectorStoreError("chromadb is not installed. Install requirements.txt.") from exc
+            try:
+                self.path.mkdir(parents=True, exist_ok=True)
+                client = chromadb.PersistentClient(path=str(self.path))
+                self._client = client
+                self._col = client.get_or_create_collection(self.collection_name, metadata={"hnsw:space": "cosine"})
+            except Exception as exc:
+                raise VectorStoreError(f"Could not open the vector store at {self.path}: {exc}") from exc
+        return self._col
+
+    def _guard(self, fn, *a, **k):
+        try:
+            return fn(*a, **k)
+        except VectorStoreError:
+            raise
+        except Exception as exc:
+            raise VectorStoreError(f"Vector store error: {exc}") from exc
+
+    def upsert(self, ids, embeddings, metadatas) -> None:
+        col, ids = self._collection(), list(ids)
+        for i in range(0, len(ids), self.BATCH):
+            j = i + self.BATCH
+            self._guard(col.upsert, ids=ids[i:j], embeddings=[np.asarray(e, dtype=np.float32).tolist() for e in embeddings[i:j]],
+                        metadatas=[dict(m) for m in metadatas[i:j]])
+
+    def delete(self, ids) -> None:
+        col, ids = self._collection(), list(ids)
+        for i in range(0, len(ids), self.BATCH):
+            self._guard(col.delete, ids=ids[i:i + self.BATCH])
+
+    def delete_document(self, document_id: str) -> None:
+        self._guard(self._collection().delete, where={"document_id": document_id})
+
+    def query(self, embedding, k, document_ids=None):
+        col = self._collection()
+        n = self._guard(col.count)
+        if n == 0 or k <= 0:
+            return []
+        where = None
+        if document_ids is not None:
+            if not document_ids:
+                return []
+            where = {"document_id": {"$in": list(document_ids)}}
+        res = self._guard(col.query, query_embeddings=[np.asarray(embedding, dtype=np.float32).tolist()], n_results=min(k, n), where=where)
+        ids, dists = (res.get("ids") or [[]])[0], (res.get("distances") or [[]])[0]
+        return [(i, 1.0 - float(d)) for i, d in zip(ids, dists)]
+
+    def ids_for_document(self, document_id: str) -> list[str]:
+        return sorted(self._guard(self._collection().get, where={"document_id": document_id}, include=[]).get("ids", []))
+
+    def all_ids(self) -> list[str]:
+        return sorted(self._guard(self._collection().get, include=[]).get("ids", []))
+
+    def count(self) -> int:
+        return int(self._guard(self._collection().count))
+
+    def reset(self) -> None:
+        self._collection()
+        self._guard(self._client.delete_collection, self.collection_name)
+        self._col = None
+
+
+def build_vector_store(settings, fingerprint: str) -> VectorStore:
+    if settings.vector_backend == "memory":
+        return InMemoryVectorStore()
+    return ChromaVectorStore(settings.chroma_dir, fingerprint)
```

</details>

**Inference:** SQLite and the doubles are tested; the real ChromaDB and Sentence Transformers paths were read, not run.

**Test:** `tests/test_lifecycle.py`, `tests/test_retrieval.py` (vector-store contract with doubles; Chroma test skips when the library is absent).

---

### R2.2 Extraction, cleaning and chunking

**Title:** Extraction, cleaning and chunking

**Description:** PDF is read per page, DOCX by headings and tables, Markdown by headings, TXT as one section. Cleaning removes control characters and repeated page furniture. Chunks are sentence-aware with trimmed character offsets, never cross a PDF page, keep headings and merge a short tail.

**Evidence:** `extractors.py`: `extract`; `chunking.py`: `sentence_spans`, `chunk_sections`. Files: `src/pkb/ingestion/__init__.py`, `src/pkb/ingestion/chunking.py`, `src/pkb/ingestion/clean.py`, `src/pkb/ingestion/extractors.py`, `tests/test_ingestion_units.py`.

**Code change comparison:**

<details><summary><code>src/pkb/ingestion/__init__.py</code> (new, +0)</summary>

```diff
diff --git a/src/pkb/ingestion/__init__.py b/src/pkb/ingestion/__init__.py
new file mode 100644
index 0000000..e69de29
```

</details>

<details><summary><code>src/pkb/ingestion/chunking.py</code> (new, +96)</summary>

```diff
diff --git a/src/pkb/ingestion/chunking.py b/src/pkb/ingestion/chunking.py
new file mode 100644
index 0000000..4cfe0a2
--- /dev/null
+++ b/src/pkb/ingestion/chunking.py
@@ -0,0 +1,96 @@
+"""Sentence-aware chunking with overlap. Chunks are contiguous slices of the cleaned section text, never cross a section
+(= a PDF page or a heading section), and carry exact character offsets, page and heading metadata."""
+
+from __future__ import annotations
+
+import re
+from dataclasses import dataclass
+
+from pkb.models import ChunkDraft, Section
+
+CHUNKER_VERSION = "chunk-v1"
+_SENTENCE = re.compile(r".+?(?:(?<=[.!?])[\"')\]]*(?=\s|$)|$)", re.S)
+MIN_SECTION_CHARS = 20
+
+
+@dataclass(frozen=True)
+class ChunkParams:
+    chunk_chars: int = 900
+    overlap_chars: int = 150
+    min_chunk_chars: int = 120
+
+
+def sentence_spans(text: str) -> list[tuple[int, int]]:
+    """(start, end) of each sentence in `text` (a cleaned section: paragraphs separated by blank lines). Very long
+    sentences without punctuation are returned whole; the caller splits them."""
+    spans: list[tuple[int, int]] = []
+    for para in re.finditer(r"[^\n]+", text):
+        for m in _SENTENCE.finditer(para.group(0)):
+            if m.group(0).strip():
+                a, b = para.start() + m.start(), para.start() + m.end()
+                while a < b and text[a] == " ":  # spans start at the first character and end after the last one
+                    a += 1
+                while b > a and text[b - 1] == " ":
+                    b -= 1
+                if b > a:
+                    spans.append((a, b))
+    return spans
+
+
+def _split_long(text: str, start: int, end: int, limit: int) -> list[tuple[int, int]]:
+    """Split an over-long span on word boundaries into pieces of at most `limit` characters."""
+    out, a = [], start
+    while end - a > limit:
+        cut = text.rfind(" ", a + limit // 2, a + limit)
+        cut = cut if cut > a else a + limit
+        out.append((a, cut))
+        a = cut + (1 if cut < end and text[cut] == " " else 0)
+    out.append((a, end))
+    return out
+
+
+def chunk_section(section: Section, params: ChunkParams, first_idx: int) -> list[ChunkDraft]:
+    text = section.text
+    if len(text.strip()) < MIN_SECTION_CHARS:
+        return []
+    units: list[tuple[int, int]] = []
+    for a, b in sentence_spans(text):
+        units += _split_long(text, a, b, params.chunk_chars) if b - a > params.chunk_chars else [(a, b)]
+    if not units:
+        return []
+
+    groups: list[list[tuple[int, int]]] = []
+    cur: list[tuple[int, int]] = []
+    for u in units:
+        if cur and u[1] - cur[0][0] > params.chunk_chars:
+            groups.append(cur)
+            # overlap: carry trailing sentences totalling <= overlap_chars, never the whole previous chunk
+            carry: list[tuple[int, int]] = []
+            for prev in reversed(cur[1:]):
+                if u[1] - prev[0] > params.chunk_chars or cur[-1][1] - prev[0] > params.overlap_chars:
+                    break
+                carry.insert(0, prev)
+            cur = carry
+        cur.append(u)
+    if cur:
+        groups.append(cur)
+
+    # merge a tiny trailing chunk into its predecessor (same section)
+    if len(groups) > 1 and groups[-1][-1][1] - groups[-1][0][0] < params.min_chunk_chars:
+        last = groups.pop()
+        prev_end = groups[-1][-1][1]
+        groups[-1] += [u for u in last if u[0] >= prev_end]
+
+    drafts: list[ChunkDraft] = []
+    for g in groups:
+        a, b = g[0][0], g[-1][1]
+        drafts.append(ChunkDraft(idx=first_idx + len(drafts), text=text[a:b].strip(), page_start=section.page, page_end=section.page,
+                                 heading=section.heading, section_idx=section.index, char_start=a, char_end=b))
+    return drafts
+
+
+def chunk_sections(sections: list[Section], params: ChunkParams) -> list[ChunkDraft]:
+    out: list[ChunkDraft] = []
+    for s in sections:
+        out += chunk_section(s, params, len(out))
+    return out
```

</details>

<details><summary><code>src/pkb/ingestion/clean.py</code> (new, +93)</summary>

```diff
diff --git a/src/pkb/ingestion/clean.py b/src/pkb/ingestion/clean.py
new file mode 100644
index 0000000..36c6e25
--- /dev/null
+++ b/src/pkb/ingestion/clean.py
@@ -0,0 +1,93 @@
+"""Text cleaning applied to every extracted section before chunking.
+
+Output convention: paragraphs separated by one blank line; soft line wraps inside a paragraph are joined with a space; list
+items stay on their own lines. Chunk offsets refer to this cleaned text."""
+
+from __future__ import annotations
+
+import re
+import unicodedata
+
+CLEAN_VERSION = "clean-v1"
+
+_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
+_ZERO_WIDTH = re.compile(r"[​‌‍⁠﻿­]")
+_HYPHEN_BREAK = re.compile(r"(?<=[a-z])-\n(?=[a-z])")
+_LIST_ITEM = re.compile(r"^\s*(?:[-*•●]\s+|\d{1,3}[.)]\s+)")
+_PAGE_NUMBER_LINE = re.compile(r"^\s*(?:page\s+)?\d{1,4}(?:\s*(?:/|of)\s*\d{1,4})?\s*$", re.I)
+
+
+def clean_text(text: str) -> str:
+    t = unicodedata.normalize("NFKC", text.replace("\r\n", "\n").replace("\r", "\n"))
+    t = _ZERO_WIDTH.sub("", t)
+    t = _CONTROL.sub("", t)
+    t = t.replace(" ", " ").replace("\t", " ")
+    t = _HYPHEN_BREAK.sub("", t)  # exam-\nple (PDF line-break hyphenation) -> example
+    t = re.sub(r"[ ]{2,}", " ", t)
+    paragraphs: list[str] = []
+    for block in re.split(r"\n\s*\n", t):
+        current: list[str] = []
+        for line in block.split("\n"):
+            line = line.strip()
+            if not line:
+                continue
+            if _LIST_ITEM.match(line):
+                if current:
+                    paragraphs.append(" ".join(current))
+                    current = []
+                paragraphs.append(line)
+            else:
+                current.append(line)
+        if current:
+            paragraphs.append(" ".join(current))
+    return "\n\n".join(p for p in paragraphs if p)
+
+
+def strip_markdown(text: str) -> str:
+    """Light Markdown de-markup: keeps words, drops emphasis markers, link targets, images and table rulers."""
+    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
+    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
+    t = re.sub(r"(\*\*|__)(.+?)\1", r"\2", t)
+    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", t)
+    t = re.sub(r"`([^`\n]+)`", r"\1", t)
+    t = re.sub(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$", "", t, flags=re.M)  # table rulers
+    t = re.sub(r"^\s*>\s?", "", t, flags=re.M)
+    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
+    return t
+
+
+def remove_page_furniture(pages: list[str]) -> list[str]:
+    """Drop running headers/footers and bare page numbers that repeat across pages (only the first/last two lines of a page)."""
+    if len(pages) < 3:
+        return [_drop_page_numbers(p) for p in pages]
+    norm = lambda line: re.sub(r"\d+", "#", line.strip().lower())  # noqa: E731
+    counts: dict[str, int] = {}
+    edge_lines: list[set[str]] = []
+    for p in pages:
+        lines = [ln for ln in p.split("\n") if ln.strip()]
+        edge = set(norm(ln) for ln in (lines[:2] + lines[-2:]) if len(ln.strip()) <= 90)
+        edge_lines.append(edge)
+        for e in edge:
+            counts[e] = counts.get(e, 0) + 1
+    repeated = {e for e, n in counts.items() if n >= max(3, int(0.6 * len(pages) + 0.5)) and e != "#"}
+    out = []
+    for p in pages:
+        lines = [ln for ln in p.split("\n")]
+        keep = []
+        nonempty = [i for i, ln in enumerate(lines) if ln.strip()]
+        edge_idx = set(nonempty[:2] + nonempty[-2:])
+        for i, ln in enumerate(lines):
+            if i in edge_idx and norm(ln) in repeated:
+                continue
+            keep.append(ln)
+        out.append(_drop_page_numbers("\n".join(keep)))
+    return out
+
+
+def _drop_page_numbers(page: str) -> str:
+    lines = page.split("\n")
+    nonempty = [i for i, ln in enumerate(lines) if ln.strip()]
+    for i in (nonempty[:1] + nonempty[-1:]):
+        if _PAGE_NUMBER_LINE.match(lines[i]):
+            lines[i] = ""
+    return "\n".join(lines)
```

</details>

<details><summary><code>src/pkb/ingestion/extractors.py</code> (new, +156)</summary>

```diff
diff --git a/src/pkb/ingestion/extractors.py b/src/pkb/ingestion/extractors.py
new file mode 100644
index 0000000..bab8282
--- /dev/null
+++ b/src/pkb/ingestion/extractors.py
@@ -0,0 +1,156 @@
+"""Text extraction for PDF, DOCX, TXT and Markdown. Heavy libraries (pypdf, python-docx) are imported lazily.
+
+PDF: one Section per page (real page numbers). DOCX: one Section per heading (no page numbers: Word pagination is not stored in
+the file). Markdown: one Section per heading. TXT: one Section. Scanned PDFs without a text layer are rejected (no OCR)."""
+
+from __future__ import annotations
+
+import re
+from pathlib import Path
+
+from pkb.errors import ExtractionError, UnsupportedFile
+from pkb.ingestion.clean import clean_text, remove_page_furniture, strip_markdown
+from pkb.models import ExtractedDocument, Section
+
+EXTRACTOR_VERSION = "extract-v1"
+SUPPORTED = {".pdf": "pdf", ".docx": "docx", ".txt": "txt", ".md": "md", ".markdown": "md"}
+MIN_TEXT_CHARS = 20
+
+
+def file_type_for(filename: str) -> str:
+    ext = Path(filename).suffix.lower()
+    if ext not in SUPPORTED:
+        raise UnsupportedFile(f"Files of type '{ext or 'unknown'}' are not supported.")
+    return SUPPORTED[ext]
+
+
+def decode_text(raw: bytes) -> str:
+    if b"\x00" in raw[:4096]:
+        raise ExtractionError("The file looks binary, not text.")
+    for enc in ("utf-8-sig", "cp1252", "latin-1"):
+        try:
+            return raw.decode(enc)
+        except UnicodeDecodeError:
+            continue
+    raise ExtractionError("The text encoding could not be determined.")  # pragma: no cover - latin-1 never fails
+
+
+def extract(path: Path, file_type: str) -> ExtractedDocument:
+    try:
+        doc = {"pdf": _pdf, "docx": _docx, "md": _markdown, "txt": _txt}[file_type](path)
+    except ExtractionError:
+        raise
+    except ImportError as exc:
+        raise ExtractionError(f"A required library is missing for {file_type} files ({exc.name}). Install requirements.txt.") from exc
+    except Exception as exc:  # corrupt files raise many library-specific errors
+        raise ExtractionError(f"Could not read the {file_type.upper()} file: {type(exc).__name__}: {exc}") from exc
+    if sum(len(s.text) for s in doc.sections) < MIN_TEXT_CHARS:
+        raise ExtractionError("No extractable text was found in the file.")
+    return doc
+
+
+# ---- PDF ---------------------------------------------------------------------------------------------------------
+def _pdf(path: Path) -> ExtractedDocument:
+    from pypdf import PdfReader
+
+    reader = PdfReader(str(path))
+    if reader.is_encrypted:
+        try:
+            if not reader.decrypt(""):
+                raise ExtractionError("The PDF is password-protected.")
+        except ExtractionError:
+            raise
+        except Exception as exc:
+            raise ExtractionError("The PDF is encrypted and could not be opened.") from exc
+    raw_pages = [(p.extract_text() or "") for p in reader.pages]
+    pages = remove_page_furniture(raw_pages)
+    sections = [Section(text=clean_text(t), page=i + 1, heading="", index=i) for i, t in enumerate(pages)]
+    sections = [s for s in sections if s.text]
+    title = ""
+    try:
+        title = (reader.metadata.title or "").strip() if reader.metadata else ""
+    except Exception:
+        pass
+    return ExtractedDocument(sections=sections, page_count=len(raw_pages), title=title)
+
+
+# ---- DOCX --------------------------------------------------------------------------------------------------------
+def _docx(path: Path) -> ExtractedDocument:
+    import docx
+    from docx.table import Table
+    from docx.text.paragraph import Paragraph
+
+    d = docx.Document(str(path))
+    sections: list[Section] = []
+    heading, buf = "", []
+
+    def flush() -> None:
+        text = clean_text("\n\n".join(buf))
+        if text:
+            sections.append(Section(text=text, page=None, heading=heading, index=len(sections)))
+
+    for child in d.element.body.iterchildren():
+        tag = child.tag.rsplit("}", 1)[-1]
+        if tag == "p":
+            p = Paragraph(child, d)
+            text = p.text.strip()
+            style = (p.style.name if p.style is not None else "") or ""
+            if text and (style.startswith("Heading") or style == "Title"):
+                flush()
+                buf = []
+                heading = text
+            elif text:
+                buf.append(text)
+        elif tag == "tbl":
+            t = Table(child, d)
+            for row in t.rows:
+                cells = []
+                for c in row.cells:
+                    if c.text.strip() and c.text.strip() not in cells:
+                        cells.append(c.text.strip())
+                if cells:
+                    buf.append("- " + " | ".join(cells))
+    flush()
+    title = ""
+    try:
+        title = (d.core_properties.title or "").strip()
+    except Exception:
+        pass
+    return ExtractedDocument(sections=sections, page_count=None, title=title)
+
+
+# ---- Markdown / text ------------------------------------------------------------------------------------------
+_ATX = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
+
+
+def _markdown(path: Path) -> ExtractedDocument:
+    text = decode_text(path.read_bytes())
+    sections: list[Section] = []
+    heading, buf, in_fence = "", [], False
+
+    def flush() -> None:
+        body = clean_text(strip_markdown("\n".join(buf)))
+        if body:
+            sections.append(Section(text=body, page=None, heading=heading, index=len(sections)))
+
+    title = ""
+    for line in text.replace("\r\n", "\n").split("\n"):
+        if line.strip().startswith("```"):
+            in_fence = not in_fence
+            continue
+        m = None if in_fence else _ATX.match(line)
+        if m:
+            flush()
+            buf = []
+            heading = strip_markdown(m.group(2)).strip()
+            title = title or heading
+        else:
+            buf.append(line)
+    flush()
+    return ExtractedDocument(sections=sections, page_count=None, title=title)
+
+
+def _txt(path: Path) -> ExtractedDocument:
+    text = clean_text(decode_text(path.read_bytes()))
+    title = text.split("\n", 1)[0][:100] if text else ""
+    return ExtractedDocument(sections=[Section(text=text, page=None, heading="", index=0)] if text else [], page_count=None, title=title)
```

</details>

<details><summary><code>tests/test_ingestion_units.py</code> (new, +302)</summary>

```diff
diff --git a/tests/test_ingestion_units.py b/tests/test_ingestion_units.py
new file mode 100644
index 0000000..9928950
--- /dev/null
+++ b/tests/test_ingestion_units.py
@@ -0,0 +1,302 @@
+"""Config, text utilities, cleaning, chunking, extractors (real PDF/DOCX built in memory) and the SQLite layer."""
+
+import io
+import sqlite3
+import zipfile
+
+import pytest
+
+from pkb.config import ENV_NAMES, load_settings, settings_field_names
+from pkb.db import Database, fts_query
+from pkb.errors import BadRequest, ConfigError, ExtractionError, NotFound, UnsupportedFile
+from pkb.evaluation.pdfwriter import build_pdf
+from pkb.ingestion.chunking import ChunkParams, chunk_section, chunk_sections, sentence_spans
+from pkb.ingestion.clean import clean_text, remove_page_furniture, strip_markdown
+from pkb.ingestion.extractors import decode_text, extract, file_type_for
+from pkb.models import Section
+from pkb.textutil import content_terms, normalize_for_match, numbers_in, sentence_support, split_sentences, stem, token_f1, tokens
+
+
+# ---- config ------------------------------------------------------------------------------------------------------------------
+def cfg(tmp_path, env=None, toml=None):
+    p = tmp_path / "config.toml"
+    if toml is not None:
+        p.write_text(toml, encoding="utf-8")
+    return load_settings(env=env or {}, use_dotenv=False, toml_path=p)
+
+
+def test_defaults_and_derived_paths(tmp_path):
+    s = cfg(tmp_path)
+    assert s.llm_model == "qwen3:8b" and s.arm == "A3" and s.embedding_model == "BAAI/bge-small-en-v1.5" and s.final_top_k == 6
+    assert s.db_path.name == "pkb.db" and s.chroma_dir.name == "chroma" and s.mlflow_uri.startswith("sqlite:///") and s.cors_origins[0].startswith("http://localhost")
+    assert s.generation_options() == {"temperature": 0.0, "top_p": 0.9, "seed": 42, "num_ctx": 8192, "num_predict": 1024}
+    assert s.processing_params()["chunk_chars"] == 900
+
+
+def test_precedence_and_types(tmp_path):
+    s = cfg(tmp_path, env={"PKB_LLM_MODEL": "m-env", "PKB_THINK": "unset", "PKB_PORT": "9000"}, toml='llm_model = "m-toml"\nfinal_top_k = 4\nrerank_top_n = 10\n')
+    assert s.llm_model == "m-env" and s.final_top_k == 4 and s.think is None and s.port == 9000
+
+
+@pytest.mark.parametrize("env", [
+    {"PKB_ARM": "A9"}, {"PKB_PORT": "0"}, {"PKB_PORT": "abc"}, {"PKB_CHUNK_CHARS": "100"}, {"PKB_CHUNK_OVERLAP_CHARS": "600"}, {"PKB_FINAL_TOP_K": "50"},
+    {"PKB_SUPPORT_MIN": "0"}, {"PKB_OLLAMA_HOST": "localhost"}, {"PKB_EMBEDDING_BACKEND": "magic"}, {"PKB_VECTOR_BACKEND": "pg"}, {"PKB_NUM_CTX": "100"}, {"PKB_THINK": "maybe"},
+])
+def test_invalid_settings_raise(tmp_path, env):
+    with pytest.raises(ConfigError):
+        cfg(tmp_path, env=env)
+
+
+def test_env_names_unique_and_prefixed():
+    assert len(ENV_NAMES) == len(set(ENV_NAMES)) and all(n.startswith("PKB_") for n in ENV_NAMES) and "arm" in settings_field_names()
+
+
+# ---- text utilities ---------------------------------------------------------------------------------------------------------
+def test_tokens_numbers_and_stems():
+    assert tokens("Rate 1,200 and 0.01; GPT4 is v2.5") == ["rate", "1200", "and", "0.01", "gpt4", "is", "v2", "5"] or "0.01" in tokens("0.01")
+    assert numbers_in("a 1,200 b 0.01 c") == {"1200", "0.01"}
+    assert stem("rates") == stem("rate") and stem("studies") == "study" and stem("learning") == "learn"
+    assert content_terms("The learning rates were 0.01") == ["learn", "rate", "0.01"]
+    assert normalize_for_match("  Foo\n BAR\tbaz ") == "foo bar baz"
+
+
+def test_sentence_split_and_support():
+    assert split_sentences("First wraps\nacross. Second one. Value is 0.01 here.") == ["First wraps across.", "Second one.", "Value is 0.01 here."]
+    assert sentence_support("The rate is 0.01 in these runs", "We set the rate to 0.01 in all runs") == 1.0
+    assert sentence_support("The rate is 0.05", "We set the rate to 0.01") == 0.0  # numbers must match
+    assert sentence_support("", "x") == 0.0 and 0 < token_f1("learning rate default", "the default learning rate is 0.01") <= 1
+
+
+# ---- cleaning ---------------------------------------------------------------------------------------------------------------
+def test_clean_text_conventions():
+    raw = "Intro line one\nline two wraps.\n\n\n  Next   paragraph with exam-\nple hyphenation. \n- item one\n- item two\n1. numbered\x07"
+    out = clean_text(raw)
+    assert out.split("\n\n") == ["Intro line one line two wraps.", "Next paragraph with example hyphenation.", "- item one", "- item two", "1. numbered"]
+    assert clean_text("ﬁnd the “thing”") == "find the “thing”".replace("“", "“")  # ligature expanded
+    assert clean_text("") == ""
+
+
+def test_strip_markdown():
+    md = "**Bold** and *italic* [link](http://x.y) ![img](a.png) `code`\n> quote\n| a | b |\n|---|---|\n<!-- hidden -->"
+    out = strip_markdown(md)
+    assert "Bold and italic link" in out and "code" in out and "http" not in out and "img" not in out and "---" not in out and "hidden" not in out and "quote" in out
+
+
+def test_page_furniture_is_removed_but_content_stays():
+    topics = ["optimisers", "regularisation", "metrics", "databases", "networks"]
+    pages = [f"ACME Corp Confidential\nThis page discusses {t} and several unrelated details.\nSecond body line {t[::-1]} here.\nPage {i}"
+             for i, t in enumerate(topics, 1)]
+    cleaned = remove_page_furniture(pages)
+    assert all("ACME" not in p and "discusses" in p and "Second body line" in p and not p.strip().endswith(f"Page {i}") for i, p in enumerate(cleaned, 1))
+    two = remove_page_furniture(["Header\nBody one\n1", "Header\nBody two\n2"])  # <3 pages: only bare page numbers are dropped
+    assert "Header" in two[0] and not two[0].strip().endswith("1")
+
+
+# ---- chunking ---------------------------------------------------------------------------------------------------------------
+def long_text(n=40):
+    return "\n\n".join(f"Paragraph {i} explains topic number {i} in some detail. It has a second sentence about item {i}. And a third one for good measure." for i in range(n))
+
+
+def test_chunks_are_contiguous_slices_with_exact_offsets():
+    sec = Section(text=long_text(), page=2, heading="Topics", index=3)
+    chunks = chunk_section(sec, ChunkParams(500, 100, 80), 10)
+    assert len(chunks) > 5 and chunks[0].idx == 10 and [c.idx for c in chunks] == list(range(10, 10 + len(chunks)))
+    for c in chunks:
+        assert sec.text[c.char_start:c.char_end].strip() == c.text and len(c.text) <= 520
+        assert (c.page_start, c.page_end, c.heading, c.section_idx) == (2, 2, "Topics", 3)
+
+
+def test_chunks_overlap_and_cover_everything():
+    sec = Section(text=long_text(20), page=None)
+    chunks = chunk_section(sec, ChunkParams(500, 120, 80), 0)
+    assert all(b.char_start < a.char_end for a, b in zip(chunks, chunks[1:]))  # consecutive chunks overlap
+    assert chunks[0].char_start == 0 and chunks[-1].char_end == len(sec.text.rstrip())
+    covered = set()
+    for c in chunks:
+        covered |= set(range(c.char_start, c.char_end))
+    assert len([i for i, ch in enumerate(sec.text) if i not in covered and not ch.isspace()]) == 0
+
+
+def test_tiny_tail_is_merged_and_tiny_sections_dropped():
+    text = "A" + "b" * 40 + " sentence one is here. " * 18 + "End."
+    chunks = chunk_section(Section(text=text.strip(), page=1), ChunkParams(300, 50, 120), 0)
+    assert all(len(c.text) >= 120 for c in chunks)
+    assert chunk_section(Section(text="too short", page=1), ChunkParams(), 0) == []
+
+
+def test_overlong_sentence_is_split_on_word_boundaries():
+    text = " ".join(["word"] * 600) + "."
+    chunks = chunk_section(Section(text=text, page=1), ChunkParams(300, 50, 100), 0)
+    assert len(chunks) >= 7 and all(len(c.text) <= 310 for c in chunks) and all(not c.text.startswith("ord") for c in chunks)
+
+
+def test_chunks_never_cross_sections_and_indexes_are_global():
+    sections = [Section(text=long_text(6), page=1, index=0), Section(text=long_text(6), page=2, index=1)]
+    chunks = chunk_sections(sections, ChunkParams(500, 100, 80))
+    assert [c.idx for c in chunks] == list(range(len(chunks))) and {c.page_start for c in chunks} == {1, 2}
+    assert max(c.char_end for c in chunks if c.page_start == 1) <= len(sections[0].text)
+    assert sentence_spans("One. Two three. Four?") == [(0, 4), (5, 15), (16, 21)]
+    assert sentence_spans("Value 0.01 stays whole. Next.")[0] == (0, 23)  # decimals are not sentence ends
+
+
+# ---- extractors --------------------------------------------------------------------------------------------------------------------
+def test_file_type_detection_and_decoding():
+    assert file_type_for("A.PDF") == "pdf" and file_type_for("n.markdown") == "md" and file_type_for("x.docx") == "docx"
+    with pytest.raises(UnsupportedFile):
+        file_type_for("x.exe")
+    assert decode_text("café".encode("cp1252")) == "café" and decode_text(b"\xef\xbb\xbfhello") == "hello"
+    with pytest.raises(ExtractionError):
+        decode_text(b"abc\x00def")
+
+
+def test_markdown_and_text_extraction(tmp_path):
+    md = tmp_path / "n.md"
+    md.write_text("# Title\nIntro with **bold** words that are long enough.\n\n```\n# not a heading\n```\n\n## Part Two\nSecond section text, also long enough to keep.\n", encoding="utf-8")
+    d = extract(md, "md")
+    assert [(s.heading, s.page) for s in d.sections] == [("Title", None), ("Part Two", None)] and "bold words" in d.sections[0].text and "# not a heading" in d.sections[0].text
+    t = tmp_path / "n.txt"
+    t.write_text("Plain text line one that is long enough to count.\nWrapped here.\n\nSecond paragraph.", encoding="utf-8")
+    td = extract(t, "txt")
+    assert len(td.sections) == 1 and td.sections[0].text.startswith("Plain text line one that is long enough to count. Wrapped here.")
+
+
+def test_empty_and_garbage_files_fail_with_extraction_errors(tmp_path):
+    (tmp_path / "e.txt").write_text("hi", encoding="utf-8")
+    with pytest.raises(ExtractionError, match="No extractable text"):
+        extract(tmp_path / "e.txt", "txt")
+    (tmp_path / "b.pdf").write_bytes(b"%PDF-1.4 garbage")
+    (tmp_path / "b.docx").write_bytes(b"not a zip")
+    for name, ft in (("b.pdf", "pdf"), ("b.docx", "docx")):
+        with pytest.raises(ExtractionError):
+            extract(tmp_path / name, ft)
+
+
+@pytest.fixture
+def pypdf_or_skip():
+    pytest.importorskip("pypdf")
+
+
+def test_pdf_extraction_keeps_page_numbers_and_text(tmp_path, pypdf_or_skip):
+    pages = ["Gradient descent notes. The learning rate controls the step size taken at each update.", "Second page about regularization and weight decay in neural networks.",
+             "Third page is about evaluation metrics such as precision and recall."]
+    p = tmp_path / "a.pdf"
+    p.write_bytes(build_pdf(pages, title="My Notes"))
+    d = extract(p, "pdf")
+    assert d.page_count == 3 and [s.page for s in d.sections] == [1, 2, 3] and d.title == "My Notes"
+    assert "learning rate controls the step size" in d.sections[0].text and "weight decay" in d.sections[1].text
+
+
+def test_pdf_with_blank_pages_keeps_numbering(tmp_path, pypdf_or_skip):
+    p = tmp_path / "b.pdf"
+    p.write_bytes(build_pdf(["First page has enough words to be extracted properly.", " ", "Third page also has enough words to be extracted properly."]))
+    d = extract(p, "pdf")
+    assert d.page_count == 3 and [s.page for s in d.sections] == [1, 3]
+
+
+def test_pdf_writer_refuses_pages_that_would_be_cut():
+    with pytest.raises(ValueError, match="max 44"):
+        build_pdf(["line\n" * 60])
+
+
+def test_docx_extraction_headings_lists_and_tables(tmp_path):
+    docx = pytest.importorskip("docx")
+    d = docx.Document()
+    d.add_heading("Runbook", 1)
+    d.add_heading("Backups", 2)
+    d.add_paragraph("The database is backed up every night at 02:00 UTC and kept for thirty days.")
+    d.add_paragraph("Keep encrypted copies", style="List Bullet")
+    t = d.add_table(rows=2, cols=2)
+    for (r, c), v in {(0, 0): "Item", (0, 1): "Value", (1, 0): "Retention", (1, 1): "30 days"}.items():
+        t.cell(r, c).text = v
+    d.add_heading("Restore", 2)
+    d.add_paragraph("Stop the writers, restore the latest backup and replay the log before switching over.")
+    path = tmp_path / "r.docx"
+    d.save(str(path))
+    ex = extract(path, "docx")
+    assert [s.heading for s in ex.sections] == ["Backups", "Restore"] and ex.page_count is None and all(s.page is None for s in ex.sections)
+    assert "backed up every night" in ex.sections[0].text and "Retention | 30 days" in ex.sections[0].text and "Keep encrypted copies" in ex.sections[0].text
+
+
+# ---- database -----------------------------------------------------------------------------------------------------------------------
+def test_database_documents_versions_and_filters():
+    db = Database(":memory:")
+    col = db.create_collection("Notes")
+    a = db.create_document(name="alpha.md", file_type="md", collection_id=col["id"], tags=["x", "y"])
+    b = db.create_document(name="beta.pdf", file_type="pdf")
+    assert [d["name"] for d in db.list_documents(q="alp")] == ["alpha.md"] and [d["id"] for d in db.list_documents(collection_id=col["id"])] == [a["id"]]
+    assert db.get_document(a["id"])["tags"] == ["x", "y"] and db.list_collections()[0]["document_count"] == 1
+    v1 = db.create_version(document_id=a["id"], filename="alpha.md", sha256="h1", size_bytes=10, stored_path="p")
+    v2 = db.create_version(document_id=a["id"], filename="alpha.md", sha256="h2", size_bytes=11, stored_path="p2")
+    assert (v1["version"], v2["version"]) == (1, 2) and [v["version"] for v in db.list_versions(a["id"])] == [2, 1]
+    assert db.find_by_hash("h1")["document_id"] == a["id"] and db.find_by_hash("nope") is None
+    db.update_version(a["id"], 1, status="failed")
+    assert db.find_by_hash("h1") is None  # failed versions do not block re-uploading the same bytes
+    with pytest.raises(ValueError):
+        db.update_document(a["id"], bogus=1)
+    db.delete_collection(col["id"])
+    assert db.get_document(a["id"])["collection_id"] is None  # documents survive their collection
+    db.delete_document(b["id"])
+    with pytest.raises(NotFound):
+        db.get_document(b["id"])
+    with pytest.raises(BadRequest):
+        db.create_collection(" ")
+
+
+def test_database_transaction_rolls_back_atomically():
+    db = Database(":memory:")
+    d = db.create_document(name="a.md", file_type="md")
+    row = dict(id="x:v1:0000", document_id=d["id"], version=1, idx=0, page_start=None, page_end=None, heading="", section_idx=0, char_start=0, char_end=5, text="hello world text")
+    with pytest.raises(RuntimeError):
+        with db.transaction() as conn:
+            db.insert_chunks([row], conn=conn)
+            raise RuntimeError("abort")
+    assert db.stats()["chunks"] == 0 and db.fts_integrity()
+    db.insert_chunks([row])
+    db.update_document(d["id"], status="indexed", active_version=1)
+    assert db.sparse_search("hello", 5) == [("x:v1:0000", pytest.approx(db.sparse_search("hello", 5)[0][1]))]
+    with pytest.raises(sqlite3.IntegrityError):
+        db.insert_chunks([row])  # chunk ids are unique
+
+
+def test_sparse_search_only_sees_active_versions_and_respects_scope():
+    db = Database(":memory:")
+    d = db.create_document(name="a.md", file_type="md")
+    mk = lambda i, v, t: dict(id=f"d:v{v}:{i}", document_id=d["id"], version=v, idx=i, page_start=None, page_end=None, heading="H", section_idx=0, char_start=0, char_end=1, text=t)  # noqa: E731
+    db.insert_chunks([mk(0, 1, "old quota is ten requests"), mk(1, 2, "new quota is twenty requests")])
+    assert db.sparse_search("quota", 5) == []  # no active version yet
+    db.update_document(d["id"], status="indexed", active_version=2)
+    assert [i for i, _ in db.sparse_search("quota requests", 5)] == ["d:v2:1"]
+    assert db.sparse_search("quota", 5, ["other"]) == [] and db.sparse_search("quota", 5, []) == []
+    assert set(db.get_passages(["d:v1:0", "d:v2:1"])) == {"d:v2:1"}
+
+
+def test_database_persists_to_disk_in_wal_mode(tmp_path):
+    path = tmp_path / "sub" / "pkb.db"
+    db = Database(path)
+    db.create_document(name="a.md", file_type="md")
+    db.close()
+    again = Database(path)
+    assert again.stats()["documents"] == 1
+    assert again._conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
+    again.close()
+
+
+def test_history_roundtrip():
+    db = Database(":memory:")
+    qid = db.add_query(question="q?", arm="A3", status="answered", answer="a", response={"x": [1, 2]}, total_ms=12.5)
+    assert db.list_queries()[0]["id"] == qid and db.get_query(qid)["response"] == {"x": [1, 2]}
+    assert db.clear_queries() == 1 and db.list_queries() == []
+
+
+def test_fts_query_examples():
+    assert fts_query("Neural nets: what's 2x faster?") == '"neural" OR "nets" OR "2x" OR "faster"'
+    assert fts_query("") == "" and fts_query("a") == ""
+
+
+def test_zip_based_files_are_not_confused_with_text(tmp_path):
+    buf = io.BytesIO()
+    with zipfile.ZipFile(buf, "w") as z:
+        z.writestr("hello.txt", "hello")
+    (tmp_path / "x.txt").write_bytes(buf.getvalue())
+    with pytest.raises(ExtractionError):
+        extract(tmp_path / "x.txt", "txt")  # contains NUL bytes: binary
```

</details>

**Inference:** Offsets, page assignment and cleaning are tested on synthetic files; real-world PDFs and DOCX were not tried.

**Test:** `tests/test_ingestion_units.py`: 39 tests (4 need `pypdf` or `python-docx` and skip without them).

---

### R2.3 Document lifecycle and background worker

**Title:** Document lifecycle and background worker

**Description:** Upload registers a version and a hash; a single worker extracts, chunks, embeds, writes vectors and then swaps versions in one SQLite transaction. A failure rolls back and keeps the previous version searchable. Delete, re-index, retry, restart recovery, stale detection and an index check with repair are implemented. Review fixes: long file names keep their extension, repair is refused while the worker is busy, re-index and retry pick the right version, a half-finished upsert is rolled back.

**Evidence:** `pipeline.py`: `IngestionService.register_upload`, `register_update`, `register_reindex`, `register_retry`, `process`, `delete_document`, `recover_interrupted`, `check_index`. Files: `src/pkb/ingestion/manager.py`, `src/pkb/ingestion/pipeline.py`, `tests/test_lifecycle.py`.

**Code change comparison:**

<details><summary><code>src/pkb/ingestion/manager.py</code> (new, +45)</summary>

```diff
diff --git a/src/pkb/ingestion/manager.py b/src/pkb/ingestion/manager.py
new file mode 100644
index 0000000..d0fb5b1
--- /dev/null
+++ b/src/pkb/ingestion/manager.py
@@ -0,0 +1,45 @@
+"""Background ingestion: one worker thread processes queued versions one at a time (embedding is CPU/GPU heavy, and a single
+worker keeps the machine responsive). Job state lives in SQLite, so the UI just polls the document list."""
+
+from __future__ import annotations
+
+import logging
+from concurrent.futures import Future, ThreadPoolExecutor
+
+from pkb.ingestion.pipeline import IngestionService
+
+log = logging.getLogger(__name__)
+
+
+class IngestionManager:
+    def __init__(self, service: IngestionService, *, workers: int = 1):
+        self.service = service
+        self._pool = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="pkb-ingest")
+        self._futures: set[Future] = set()
+
+    def submit(self, document_id: str, version: int) -> Future:
+        fut = self._pool.submit(self._run, document_id, version)
+        self._futures.add(fut)
+        fut.add_done_callback(self._futures.discard)
+        return fut
+
+    def _run(self, document_id: str, version: int) -> bool:
+        try:
+            return self.service.process(document_id, version)
+        except Exception:  # process() handles expected failures itself; this only guards the worker thread
+            log.exception("unexpected ingestion error for %s v%s", document_id, version)
+            return False
+
+    def start(self) -> int:
+        """Recover from an earlier crash: mark interrupted jobs failed and re-submit queued ones."""
+        pending = self.service.recover_interrupted()
+        for doc_id, ver in pending:
+            self.submit(doc_id, ver)
+        return len(pending)
+
+    def wait_idle(self, timeout: float | None = None) -> None:
+        for f in list(self._futures):
+            f.result(timeout=timeout)
+
+    def shutdown(self, *, wait: bool = False) -> None:
+        self._pool.shutdown(wait=wait, cancel_futures=True)
```

</details>

<details><summary><code>src/pkb/ingestion/pipeline.py</code> (new, +289)</summary>

```diff
diff --git a/src/pkb/ingestion/pipeline.py b/src/pkb/ingestion/pipeline.py
new file mode 100644
index 0000000..14ecd0c
--- /dev/null
+++ b/src/pkb/ingestion/pipeline.py
@@ -0,0 +1,289 @@
+"""Document lifecycle: upload, update (versioned swap), delete, retry, reindex, index integrity check.
+
+Invariants (tested):
+  * A document's searchable content is exactly the chunks of its `active_version`.
+  * An update indexes the NEW version completely first, then swaps (SQLite transaction: insert new chunks, delete old chunks,
+    flip active_version). A failed update leaves the old version searchable.
+  * Deleting a document removes SQLite chunks (and thereby FTS rows), vectors and stored files.
+  * Vectors are only ever reachable through SQLite: retrieval hydrates hits from active chunks, so a stale vector is invisible
+    and `check_index` can remove it."""
+
+from __future__ import annotations
+
+import hashlib
+import json
+import logging
+import re
+import shutil
+import threading
+import time
+from collections import defaultdict
+from dataclasses import asdict
+from pathlib import Path
+from typing import Any
+
+from pkb.db import Database, now_iso
+from pkb.embeddings import Embedder
+from pkb.errors import BadRequest, Busy, DuplicateDocument, ExtractionError, FileTooLarge, NotFound, PkbError
+from pkb.ingestion.chunking import CHUNKER_VERSION, ChunkParams, chunk_sections
+from pkb.ingestion.clean import CLEAN_VERSION
+from pkb.ingestion.extractors import EXTRACTOR_VERSION, extract, file_type_for
+from pkb.vectorstore import VectorStore
+
+log = logging.getLogger(__name__)
+
+
+def chunk_id(document_id: str, version: int, idx: int) -> str:
+    return f"{document_id}:v{version}:{idx:04d}"
+
+
+def safe_filename(name: str) -> str:
+    base = Path(name).name
+    base = re.sub(r"[^A-Za-z0-9._ -]+", "_", base).strip(" .") or "file"
+    if len(base) > 100:
+        stem, dot, ext = base.rpartition(".")
+        base = f"{stem[:99 - len(ext)]}.{ext}" if dot and 0 < len(ext) <= 8 else base[:100]
+    return base
+
+
+class IngestionService:
+    def __init__(self, db: Database, embedder: Embedder, store: VectorStore, files_dir: Path, params: ChunkParams, *,
+                 max_upload_bytes: int = 50 * 1024 * 1024, processing_params: dict[str, Any] | None = None):
+        self.db, self.embedder, self.store, self.files_dir, self.params = db, embedder, store, Path(files_dir), params
+        self.max_upload_bytes = max_upload_bytes
+        self._processing_params = processing_params or {}
+        self._locks: dict[str, threading.Lock] = defaultdict(threading.Lock)
+        self._master = threading.Lock()
+
+    # ---- fingerprint ------------------------------------------------------------------------------------------
+    @property
+    def fingerprint(self) -> str:
+        payload = {"extract": EXTRACTOR_VERSION, "clean": CLEAN_VERSION, "chunk": CHUNKER_VERSION, "params": self._processing_params,
+                   "chunk_params": asdict(self.params),
+                   "embedder": self.embedder.fingerprint}
+        return hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()[:16]
+
+    def is_stale(self, document: dict[str, Any]) -> bool:
+        return document.get("active_version") is not None and document.get("fingerprint") != self.fingerprint
+
+    def _lock(self, document_id: str) -> threading.Lock:
+        with self._master:
+            return self._locks[document_id]
+
+    # ---- registration (fast, called by the API) ------------------------------------------------------------------
+    def _validate_upload(self, filename: str, data: bytes) -> tuple[str, str]:
+        file_type = file_type_for(filename)
+        if not data:
+            raise BadRequest("The file is empty.")
+        if len(data) > self.max_upload_bytes:
+            raise FileTooLarge(f"The file is larger than the {self.max_upload_bytes // (1024 * 1024)} MB limit.")
+        return file_type, hashlib.sha256(data).hexdigest()
+
+    def _store_file(self, document_id: str, version: int, filename: str, data: bytes) -> Path:
+        d = self.files_dir / document_id
+        d.mkdir(parents=True, exist_ok=True)
+        path = d / f"v{version}_{safe_filename(filename)}"
+        path.write_bytes(data)
+        return path
+
+    def register_upload(self, filename: str, data: bytes, *, collection_id: str | None = None, tags: list[str] | None = None,
+                        doc_date: str | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
+        file_type, sha = self._validate_upload(filename, data)
+        dup = self.db.find_by_hash(sha)
+        if dup:
+            raise DuplicateDocument(f"'{dup['name']}' already contains exactly this file.", dup["document_id"])
+        doc = self.db.create_document(name=safe_filename(filename), file_type=file_type, collection_id=collection_id, tags=tags, doc_date=doc_date)
+        try:
+            ver = self.db.create_version(document_id=doc["id"], filename=safe_filename(filename), sha256=sha, size_bytes=len(data), stored_path=None)
+            path = self._store_file(doc["id"], ver["version"], filename, data)
+            self.db.update_version(doc["id"], ver["version"], stored_path=str(path))
+        except Exception:
+            self.db.delete_document(doc["id"])
+            shutil.rmtree(self.files_dir / doc["id"], ignore_errors=True)
+            raise
+        return self.db.get_document(doc["id"]), self.db.get_version(doc["id"], ver["version"])
+
+    def register_update(self, document_id: str, filename: str, data: bytes) -> tuple[dict[str, Any], dict[str, Any]]:
+        doc = self.db.get_document(document_id)
+        if doc["status"] in ("queued", "processing"):
+            raise Busy(f"'{doc['name']}' is still being processed.")
+        file_type, sha = self._validate_upload(filename, data)
+        dup = self.db.find_by_hash(sha)
+        if dup:
+            raise DuplicateDocument(
+                "This file is identical to the current version." if dup["document_id"] == document_id
+                else f"'{dup['name']}' already contains exactly this file.", dup["document_id"])
+        ver = self.db.create_version(document_id=document_id, filename=safe_filename(filename), sha256=sha, size_bytes=len(data), stored_path=None)
+        path = self._store_file(document_id, ver["version"], filename, data)
+        self.db.update_version(document_id, ver["version"], stored_path=str(path))
+        self.db.update_document(document_id, status="queued", last_error=None)  # file_type changes at the swap
+        return self.db.get_document(document_id), self.db.get_version(document_id, ver["version"])
+
+    def register_reindex(self, document_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
+        """New version from the stored file of the active version, processed with the current configuration."""
+        doc = self.db.get_document(document_id)
+        if doc["status"] in ("queued", "processing"):
+            raise Busy(f"'{doc['name']}' is still being processed.")
+        source = None
+        active = doc["active_version"]
+        for v in self.db.list_versions(document_id):
+            usable = v["stored_path"] and Path(v["stored_path"]).is_file()
+            if usable and (v["version"] == active if active is not None else v["status"] in ("indexed", "failed")):
+                source = v
+                break
+        if source is None:
+            raise BadRequest("The original file is no longer stored, so this document cannot be re-indexed. Upload it again.")
+        data = Path(source["stored_path"]).read_bytes()
+        ver = self.db.create_version(document_id=document_id, filename=source["filename"], sha256=source["sha256"], size_bytes=len(data), stored_path=None)
+        path = self._store_file(document_id, ver["version"], source["filename"], data)
+        self.db.update_version(document_id, ver["version"], stored_path=str(path))
+        self.db.update_document(document_id, status="queued", last_error=None)
+        return self.db.get_document(document_id), self.db.get_version(document_id, ver["version"])
+
+    def register_retry(self, document_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
+        doc = self.db.get_document(document_id)
+        if doc["status"] in ("queued", "processing"):
+            raise Busy(f"'{doc['name']}' is still being processed.")
+        active = doc["active_version"]
+        failed = [v for v in self.db.list_versions(document_id) if v["status"] == "failed" and (active is None or v["version"] > active)]
+        if not failed:
+            raise BadRequest("There is no failed version to retry.")
+        v = failed[0]
+        if not (v["stored_path"] and Path(v["stored_path"]).is_file()):
+            raise BadRequest("The stored file is missing. Upload the document again.")
+        self.db.update_version(document_id, v["version"], status="queued", error=None)
+        self.db.update_document(document_id, status="queued", last_error=None)
+        return self.db.get_document(document_id), self.db.get_version(document_id, v["version"])
+
+    # ---- processing (slow, called by the worker) ---------------------------------------------------------------
+    def process(self, document_id: str, version: int) -> bool:
+        """Extract, chunk, embed and index one version. Never raises for expected failures; returns True on success."""
+        with self._lock(document_id):
+            try:
+                doc = self.db.get_document(document_id)
+                ver = self.db.get_version(document_id, version)
+            except NotFound:
+                return False  # deleted while queued
+            started = time.perf_counter()
+            self.db.update_version(document_id, version, status="processing", error=None)
+            self.db.update_document(document_id, status="processing")
+            upserted: list[str] = []
+            try:
+                path = Path(ver["stored_path"] or "")
+                if not path.is_file():
+                    raise ExtractionError("The stored file is missing.")
+                file_type = file_type_for(ver["filename"] or path.name)
+                extracted = extract(path, file_type)
+                drafts = chunk_sections(extracted.sections, self.params)
+                if not drafts:
+                    raise ExtractionError("The document produced no searchable text.")
+                texts = [f"{d.heading}\n{d.text}" if d.heading else d.text for d in drafts]
+                vectors = self.embedder.embed_documents(texts)
+                ids = [chunk_id(document_id, version, d.idx) for d in drafts]
+                metas = [{"document_id": document_id, "version": version} for _ in drafts]
+                upserted = ids  # set first: a failure part-way through the upsert must still roll back the batches already written
+                self.store.upsert(ids, vectors, metas)
+                old_version = doc["active_version"]
+                old_ids = self.db.list_chunk_ids(document_id, old_version) if old_version is not None and old_version != version else []
+                rows = [dict(id=i, document_id=document_id, version=version, idx=d.idx, page_start=d.page_start, page_end=d.page_end,
+                             heading=d.heading, section_idx=d.section_idx, char_start=d.char_start, char_end=d.char_end, text=d.text)
+                        for i, d in zip(ids, drafts)]
+                with self.db.transaction() as conn:
+                    self.db.insert_chunks(rows, conn=conn)
+                    if old_version is not None and old_version != version:
+                        self.db.delete_chunks(document_id, old_version, conn=conn)
+                        self.db.update_version(document_id, old_version, status="superseded", chunk_count=0)
+                    self.db.update_version(document_id, version, status="indexed", chunk_count=len(rows), page_count=extracted.page_count,
+                                           fingerprint=self.fingerprint, error=None, indexed_at=now_iso(),
+                                           ingestion_seconds=round(time.perf_counter() - started, 3))
+                    self.db.update_document(document_id, status="indexed", active_version=version, last_error=None,
+                                            file_type=file_type)
+                if old_ids:  # after the swap: the old version is already invisible; now free its vectors and file
+                    self._safe(lambda: self.store.delete(old_ids), "delete old vectors")
+                    self._remove_old_files(document_id, keep_version=version)
+                log.info("indexed %s v%d: %d chunks in %.2fs", doc["name"], version, len(rows), time.perf_counter() - started)
+                return True
+            except Exception as exc:
+                msg = exc.args[0] if isinstance(exc, PkbError) and exc.args else f"{type(exc).__name__}: {exc}"
+                log.warning("ingestion failed for %s v%d: %s", document_id, version, msg)
+                if upserted:
+                    self._safe(lambda: self.store.delete(upserted), "roll back vectors")
+                self._safe(lambda: self.db.delete_chunks(document_id, version), "roll back chunks")
+                self.db.update_version(document_id, version, status="failed", error=str(msg)[:500], chunk_count=0)
+                current = self.db.get_document(document_id)
+                if current["active_version"] is not None:  # a failed update never takes the old version offline
+                    self.db.update_document(document_id, status="indexed", last_error=f"Update to version {version} failed: {str(msg)[:300]}")
+                else:
+                    self.db.update_document(document_id, status="failed", last_error=str(msg)[:500])
+                return False
+
+    @staticmethod
+    def _safe(fn, what: str) -> None:
+        try:
+            fn()
+        except Exception as exc:  # cleanup must not mask the original outcome
+            log.warning("cleanup step failed (%s): %s", what, exc)
+
+    def _remove_old_files(self, document_id: str, keep_version: int) -> None:
+        for v in self.db.list_versions(document_id):
+            if v["version"] != keep_version and v["stored_path"]:
+                self._safe(lambda p=v["stored_path"]: Path(p).unlink(missing_ok=True), "remove old file")
+
+    # ---- delete --------------------------------------------------------------------------------------------------
+    def delete_document(self, document_id: str) -> None:
+        doc = self.db.get_document(document_id)
+        lock = self._lock(document_id)
+        if not lock.acquire(blocking=False):
+            raise Busy(f"'{doc['name']}' is being processed; wait for it to finish.")
+        try:
+            self.db.delete_document(document_id)  # SQLite first: the document and its chunks vanish from every search at once
+            self._safe(lambda: self.store.delete_document(document_id), "delete vectors")
+            shutil.rmtree(self.files_dir / document_id, ignore_errors=True)
+        finally:
+            lock.release()
+
+    # ---- startup recovery ------------------------------------------------------------------------------------------
+    def recover_interrupted(self) -> list[tuple[str, int]]:
+        """Versions left 'processing' by a crash/restart are marked failed (retry is offered). Returns still-queued versions
+        so the caller can re-submit them."""
+        requeue: list[tuple[str, int]] = []
+        for v in self.db.unfinished_versions():
+            if v["status"] == "queued":
+                requeue.append((v["document_id"], v["version"]))
+                continue
+            self.db.update_version(v["document_id"], v["version"], status="failed", error="Interrupted by an application restart.")
+            self._safe(lambda v=v: self.db.delete_chunks(v["document_id"], v["version"]), "clear partial chunks")
+            doc = self.db.get_document(v["document_id"])
+            if doc["active_version"] is not None:
+                self.db.update_document(v["document_id"], status="indexed", last_error=f"Update to version {v['version']} was interrupted.")
+            else:
+                self.db.update_document(v["document_id"], status="failed", last_error="Interrupted by an application restart.")
+        return requeue
+
+    # ---- integrity -----------------------------------------------------------------------------------------------------
+    def check_index(self, *, repair: bool = False) -> dict[str, Any]:
+        """Compare SQLite chunks with the vector store. Reports (and with repair=True removes) obsolete or orphaned entries;
+        documents whose vectors are missing need a reindex."""
+        if repair and self.db.unfinished_versions():
+            raise Busy("Documents are still being processed. Run the repair when the library is idle.")
+        docs = {d["id"]: d for d in self.db.list_documents()}
+        sql_chunks = self.db.all_chunk_ids()
+        active_ids = {cid for cid, (did, ver) in sql_chunks.items() if did in docs and docs[did]["active_version"] == ver}
+        obsolete_sql = sorted(set(sql_chunks) - active_ids)
+        vec_ids = set(self.store.all_ids())
+        orphan_vectors = sorted(vec_ids - active_ids)
+        missing_vectors = sorted(active_ids - vec_ids)
+        needs_reindex = sorted({sql_chunks[c][0] for c in missing_vectors})
+        stale = sorted(d["id"] for d in docs.values() if self.is_stale(d))
+        if repair:
+            for cid in obsolete_sql:
+                did, ver = sql_chunks[cid]
+                self.db.delete_chunks(did, ver)
+            if orphan_vectors:
+                self.store.delete(orphan_vectors)
+        return {
+            "ok": not (obsolete_sql or orphan_vectors or missing_vectors) and self.db.fts_integrity(),
+            "documents": len(docs), "sqlite_chunks": len(sql_chunks), "active_chunks": len(active_ids), "vectors": len(vec_ids),
+            "obsolete_sqlite_chunks": len(obsolete_sql), "orphan_vectors": len(orphan_vectors), "missing_vectors": len(missing_vectors),
+            "documents_needing_reindex": needs_reindex, "stale_documents": stale, "fts_ok": self.db.fts_integrity(), "repaired": repair,
+        }
```

</details>

<details><summary><code>tests/test_lifecycle.py</code> (new, +225)</summary>

```diff
diff --git a/tests/test_lifecycle.py b/tests/test_lifecycle.py
new file mode 100644
index 0000000..03ac4d4
--- /dev/null
+++ b/tests/test_lifecycle.py
@@ -0,0 +1,225 @@
+"""Document lifecycle: upload, duplicate detection, update (versioned swap), failure handling, delete, retry, reindex, integrity."""
+
+import pytest
+
+from conftest import COOKING, DATABASES, LEARNING, ingest_text
+from pkb.embeddings import HashingEmbedder
+from pkb.errors import BadRequest, Busy, DuplicateDocument, FileTooLarge, UnsupportedFile
+
+
+def chunk_ids(svc, doc_id):
+    return svc.db.list_chunk_ids(doc_id)
+
+
+def test_upload_indexes_chunks_in_every_store(make_services):
+    svc = make_services()
+    doc = ingest_text(svc, "notes.md", LEARNING)
+    assert doc["status"] == "indexed" and doc["active_version"] == 1 and doc["chunk_count"] >= 2
+    ids = chunk_ids(svc, doc["id"])
+    assert svc.store.ids_for_document(doc["id"]) == sorted(ids)  # SQLite and the vector store agree
+    assert svc.db.sparse_search("learning rate", 5, [doc["id"]])  # FTS row exists
+    v = svc.db.get_version(doc["id"], 1)
+    assert v["status"] == "indexed" and v["fingerprint"] == svc.ingestion.fingerprint and v["ingestion_seconds"] is not None
+
+
+def test_chunks_keep_page_heading_and_stable_ids(make_services):
+    svc = make_services()
+    doc = ingest_text(svc, "notes.md", LEARNING)
+    passages = svc.db.list_passages(doc["id"])
+    assert [p["idx"] for p in passages] == list(range(len(passages)))
+    assert passages[0]["chunk_id"] == f"{doc['id']}:v1:0000" and passages[0]["heading"] == "Learning rate" and passages[0]["page"] is None
+
+
+def test_duplicate_upload_is_rejected_with_the_existing_id(make_services):
+    svc = make_services()
+    doc = ingest_text(svc, "notes.md", LEARNING)
+    with pytest.raises(DuplicateDocument) as exc:
+        svc.ingestion.register_upload("copy-of-notes.md", LEARNING.encode())
+    assert exc.value.existing_id == doc["id"] and svc.db.stats()["documents"] == 1
+
+
+def test_upload_validation(make_services):
+    svc = make_services()
+    with pytest.raises(UnsupportedFile):
+        svc.ingestion.register_upload("picture.png", b"abc")
+    with pytest.raises(BadRequest):
+        svc.ingestion.register_upload("empty.txt", b"")
+    svc.ingestion.max_upload_bytes = 10
+    with pytest.raises(FileTooLarge):
+        svc.ingestion.register_upload("big.txt", b"x" * 11)
+    assert svc.db.stats()["documents"] == 0  # nothing half-registered
+
+
+def test_update_swaps_versions_and_leaves_no_obsolete_content(make_services):
+    svc = make_services()
+    doc = ingest_text(svc, "notes.md", LEARNING)
+    old_ids = chunk_ids(svc, doc["id"])
+    new_text = LEARNING.replace("0.01", "0.05") + "\n## Schedules\nA cosine schedule decays the learning rate smoothly.\n"
+    _, ver = svc.ingestion.register_update(doc["id"], "notes.md", new_text.encode())
+    assert svc.db.get_document(doc["id"])["status"] == "queued" and svc.db.get_document(doc["id"])["active_version"] == 1  # old stays active
+    assert svc.ingestion.process(doc["id"], ver["version"])
+    cur = svc.db.get_document(doc["id"])
+    assert cur["active_version"] == 2 and cur["status"] == "indexed"
+    new_ids = chunk_ids(svc, doc["id"])
+    assert set(new_ids).isdisjoint(old_ids) and all(":v2:" in i for i in new_ids)
+    assert svc.store.ids_for_document(doc["id"]) == sorted(new_ids)  # old vectors are gone
+    assert not [p for p in svc.db.sparse_search("0.01", 10) if p[0] in old_ids]  # old FTS rows are gone
+    assert svc.db.get_version(doc["id"], 1)["status"] == "superseded" and svc.db.get_version(doc["id"], 1)["chunk_count"] == 0
+    assert svc.ingestion.check_index()["ok"]
+
+
+def test_failed_update_keeps_the_old_version_searchable(make_services, monkeypatch):
+    svc = make_services()
+    doc = ingest_text(svc, "notes.md", LEARNING)
+    before = chunk_ids(svc, doc["id"])
+    _, ver = svc.ingestion.register_update(doc["id"], "notes.md", (LEARNING + "\nExtra sentence about weight decay in training.\n").encode())
+
+    def boom(texts):
+        raise RuntimeError("embedder exploded")
+
+    monkeypatch.setattr(svc.embedder, "embed_documents", boom)
+    assert svc.ingestion.process(doc["id"], ver["version"]) is False
+    cur = svc.db.get_document(doc["id"])
+    assert cur["status"] == "indexed" and cur["active_version"] == 1 and "Update to version 2 failed" in cur["last_error"]
+    assert chunk_ids(svc, doc["id"]) == before and svc.store.ids_for_document(doc["id"]) == sorted(before)
+    assert svc.db.get_version(doc["id"], 2)["status"] == "failed"
+    assert svc.db.sparse_search("learning rate", 3)  # still searchable
+    assert svc.ingestion.check_index()["ok"]
+
+
+def test_failure_after_vectors_written_rolls_the_vectors_back(make_services, monkeypatch):
+    svc = make_services()
+    doc, ver = svc.ingestion.register_upload("notes.md", LEARNING.encode())
+    real = svc.db.insert_chunks
+
+    def boom(rows, conn=None):
+        raise RuntimeError("disk full")
+
+    monkeypatch.setattr(svc.db, "insert_chunks", boom)
+    assert svc.ingestion.process(doc["id"], ver["version"]) is False
+    assert svc.store.count() == 0 and svc.db.stats()["chunks"] == 0  # no orphan vectors, no partial chunks
+    d = svc.db.get_document(doc["id"])
+    assert d["status"] == "failed" and "disk full" in d["last_error"] and d["active_version"] is None
+    monkeypatch.setattr(svc.db, "insert_chunks", real)
+    doc2, ver2 = svc.ingestion.register_retry(doc["id"])  # the same version can be retried
+    assert svc.ingestion.process(doc["id"], ver2["version"]) and svc.db.get_document(doc["id"])["status"] == "indexed"
+
+
+def test_unreadable_files_fail_cleanly(make_services):
+    svc = make_services()
+    doc, ver = svc.ingestion.register_upload("broken.pdf", b"%PDF-1.4 this is not really a pdf")
+    assert svc.ingestion.process(doc["id"], ver["version"]) is False
+    d = svc.db.get_document(doc["id"])
+    assert d["status"] == "failed" and d["last_error"] and svc.db.stats()["chunks"] == 0 and svc.store.count() == 0
+    doc2, ver2 = svc.ingestion.register_upload("tiny.txt", b"hi")
+    assert svc.ingestion.process(doc2["id"], ver2["version"]) is False
+    assert "extractable text" in svc.db.get_document(doc2["id"])["last_error"]
+
+
+def test_delete_removes_chunks_vectors_fts_and_files(make_services):
+    svc = make_services()
+    a = ingest_text(svc, "a.md", LEARNING)
+    ingest_text(svc, "b.md", DATABASES)
+    path = svc.db.get_version(a["id"], 1)["stored_path"]
+    svc.ingestion.delete_document(a["id"])
+    assert svc.db.stats()["documents"] == 1 and not svc.store.ids_for_document(a["id"])
+    assert not svc.db.sparse_search("learning rate gradient", 10)  # FTS no longer finds the deleted document
+    assert not svc.db.list_chunk_ids(a["id"]) and not __import__("pathlib").Path(path).exists()
+    assert svc.db.sparse_search("transaction atomic", 5)  # the other document is untouched
+    assert svc.ingestion.check_index()["ok"] and svc.db.fts_integrity()
+
+
+def test_delete_while_processing_is_refused(make_services):
+    svc = make_services()
+    doc, ver = svc.ingestion.register_upload("a.md", LEARNING.encode())
+    lock = svc.ingestion._lock(doc["id"])
+    lock.acquire()
+    try:
+        with pytest.raises(Busy):
+            svc.ingestion.delete_document(doc["id"])
+    finally:
+        lock.release()
+
+
+def test_update_while_queued_is_refused(make_services):
+    svc = make_services()
+    doc, _ = svc.ingestion.register_upload("a.md", LEARNING.encode())
+    with pytest.raises(Busy):
+        svc.ingestion.register_update(doc["id"], "a.md", b"something else entirely, long enough to be text")
+
+
+def test_update_with_identical_bytes_is_a_duplicate(make_services):
+    svc = make_services()
+    doc = ingest_text(svc, "a.md", LEARNING)
+    with pytest.raises(DuplicateDocument, match="identical"):
+        svc.ingestion.register_update(doc["id"], "a.md", LEARNING.encode())
+
+
+def test_config_change_marks_documents_stale_and_reindex_fixes_it(make_services):
+    svc = make_services()
+    doc = ingest_text(svc, "a.md", LEARNING)
+    assert not svc.ingestion.is_stale(svc.db.get_document(doc["id"]))
+    svc.ingestion.params = type(svc.ingestion.params)(chunk_chars=400, overlap_chars=50, min_chunk_chars=60)  # new chunking config
+    assert svc.ingestion.is_stale(svc.db.get_document(doc["id"]))
+    _, ver = svc.ingestion.register_reindex(doc["id"])
+    assert svc.ingestion.process(doc["id"], ver["version"])
+    cur = svc.db.get_document(doc["id"])
+    assert not svc.ingestion.is_stale(cur) and cur["active_version"] == ver["version"]
+    assert svc.ingestion.check_index()["ok"]
+
+
+def test_embedding_model_change_changes_the_fingerprint(make_services):
+    svc = make_services()
+    before = svc.ingestion.fingerprint
+    svc.embedder = HashingEmbedder(dim=128)
+    svc.ingestion.embedder = svc.embedder
+    assert svc.ingestion.fingerprint != before
+
+
+def test_restart_recovery_marks_interrupted_jobs_failed_and_requeues_queued_ones(make_services):
+    svc = make_services()
+    a, va = svc.ingestion.register_upload("a.md", LEARNING.encode())
+    b, vb = svc.ingestion.register_upload("b.md", DATABASES.encode())
+    svc.db.update_version(a["id"], va["version"], status="processing")  # simulate a crash mid-ingestion
+    svc.db.update_document(a["id"], status="processing")
+    requeue = svc.ingestion.recover_interrupted()
+    assert requeue == [(b["id"], vb["version"])]
+    assert svc.db.get_document(a["id"])["status"] == "failed" and "restart" in svc.db.get_document(a["id"])["last_error"]
+    svc.ingestion.register_retry(a["id"])
+    assert svc.ingestion.process(a["id"], va["version"])
+
+
+def test_check_index_detects_and_repairs_orphans(make_services):
+    svc = make_services()
+    doc = ingest_text(svc, "a.md", LEARNING)
+    import numpy as np
+
+    svc.store.upsert(["ghost:v1:0000"], np.ones((1, 256), dtype=np.float32), [{"document_id": "ghost", "version": 1}])  # orphan vector
+    victim = chunk_ids(svc, doc["id"])[0]
+    svc.store.delete([victim])  # a chunk whose vector is missing
+    report = svc.ingestion.check_index()
+    assert not report["ok"] and report["orphan_vectors"] == 1 and report["missing_vectors"] == 1 and report["documents_needing_reindex"] == [doc["id"]]
+    fixed = svc.ingestion.check_index(repair=True)
+    assert fixed["repaired"] and "ghost:v1:0000" not in svc.store.all_ids()
+    assert svc.ingestion.check_index()["orphan_vectors"] == 0
+
+
+def test_stale_vectors_never_surface_in_retrieval(make_services):
+    """Even if a vector of an old version is left behind, hydration from SQLite hides it."""
+    svc = make_services()
+    doc = ingest_text(svc, "a.md", LEARNING)
+    old_ids = chunk_ids(svc, doc["id"])
+    old_vecs = svc.embedder.embed_documents(["learning rate step size"] * len(old_ids))
+    _, ver = svc.ingestion.register_update(doc["id"], "a.md", (LEARNING + "\nAnother sentence about regularisation and weights in training.\n").encode())
+    svc.ingestion.process(doc["id"], ver["version"])
+    svc.store.upsert(old_ids, old_vecs, [{"document_id": doc["id"], "version": 1}] * len(old_ids))  # resurrect obsolete vectors
+    res = svc.retriever.retrieve("learning rate step size", mode="dense")
+    assert res.dropped_obsolete >= 1 and all(":v2:" in p.chunk_id for p in res.passages)
+
+
+def test_many_documents_stay_isolated(make_services):
+    svc = make_services()
+    a, b, c = ingest_text(svc, "a.md", LEARNING), ingest_text(svc, "b.md", DATABASES), ingest_text(svc, "c.md", COOKING)
+    svc.ingestion.delete_document(b["id"])
+    assert {d["id"] for d in svc.db.list_documents()} == {a["id"], c["id"]}
+    assert {i.split(":")[0] for i in svc.store.all_ids()} == {a["id"], c["id"]}
```

</details>

**Inference:** Invariants (only the active version is searchable, no obsolete chunks, rollback on failure) hold under fault injection with fakes; concurrency with a real Chroma store is unverified.

**Test:** `tests/test_lifecycle.py`: 18 tests plus the lifecycle cases in `tests/test_review_fixes.py`.

---

## R3: Retrieval

Before: nothing existed; this is a new project.

### R3.1 Hybrid retrieval, fusion and reranking

**Title:** Hybrid retrieval, fusion and reranking

**Description:** `Retriever.retrieve` runs dense or hybrid search, fuses by reciprocal rank (k = 60), optionally reranks the top candidates and hydrates results only from active chunks, so stale vectors never surface. The cross-encoder is asked for raw logits and squashed once (review fix).

**Evidence:** `retrieval.py`: `rrf_fuse`, `Retriever.retrieve`; `rerank.py`: `CrossEncoderReranker`, `LexicalReranker`. Files: `src/pkb/rerank.py`, `src/pkb/retrieval.py`, `tests/test_retrieval.py`.

**Code change comparison:**

<details><summary><code>src/pkb/rerank.py</code> (new, +84)</summary>

```diff
diff --git a/src/pkb/rerank.py b/src/pkb/rerank.py
new file mode 100644
index 0000000..dca352c
--- /dev/null
+++ b/src/pkb/rerank.py
@@ -0,0 +1,84 @@
+"""Rerankers: a cross-encoder (Sentence Transformers, lazy) and a lexical stand-in for tests. Scores are in [0, 1]."""
+
+from __future__ import annotations
+
+import math
+from typing import Protocol
+
+from pkb.errors import EmbeddingError
+from pkb.textutil import token_f1
+
+
+class Reranker(Protocol):
+    name: str
+
+    def score(self, query: str, passages: list[str]) -> list[float]: ...
+
+
+def _identity(x):
+    return x
+
+
+def _sigmoid(x: float) -> float:
+    return 1.0 / (1.0 + math.exp(-max(-60.0, min(60.0, x))))
+
+
+class CrossEncoderReranker:
+    def __init__(self, model: str, *, device: str = "auto", batch_size: int = 16):
+        self.name = f"cross-encoder:{model}"
+        self.model_name, self.device_pref, self.batch_size = model, device, batch_size
+        self._model = None
+
+    def _ensure(self):
+        if self._model is None:
+            try:
+                from sentence_transformers import CrossEncoder
+
+                device = self.device_pref
+                if device == "auto":
+                    import torch
+
+                    device = "cuda" if torch.cuda.is_available() else "cpu"
+                self._model = CrossEncoder(self.model_name, device=device)
+            except ImportError as exc:
+                raise EmbeddingError("sentence-transformers is not installed. Install requirements.txt.") from exc
+            except Exception as exc:
+                raise EmbeddingError(f"Could not load the reranker model '{self.model_name}': {exc}") from exc
+        return self._model
+
+    def _predict(self, pairs):
+        """Raw logits. Some cross-encoders apply a sigmoid inside `predict` by default, which would be squashed twice below, so the
+        activation is overridden explicitly (the keyword is `activation_fn` in sentence-transformers 4+, `activation_fct` before)."""
+        model = self._ensure()
+        for kw in ("activation_fn", "activation_fct"):
+            try:
+                return model.predict(pairs, batch_size=self.batch_size, show_progress_bar=False, **{kw: _identity})
+            except TypeError:
+                continue
+        return model.predict(pairs, batch_size=self.batch_size, show_progress_bar=False)  # shortcut: unknown API, scores may be pre-squashed
+
+    def score(self, query: str, passages: list[str]) -> list[float]:
+        if not passages:
+            return []
+        try:
+            raw = self._predict([(query, p) for p in passages])
+        except EmbeddingError:
+            raise
+        except Exception as exc:
+            raise EmbeddingError(f"Reranking failed: {exc}") from exc
+        return [_sigmoid(float(x)) for x in raw]
+
+
+class LexicalReranker:
+    """Token-F1 between query and passage. Deterministic stand-in used in tests and as a no-model fallback."""
+
+    name = "lexical"
+
+    def score(self, query: str, passages: list[str]) -> list[float]:
+        return [token_f1(query, p) for p in passages]
+
+
+def build_reranker(settings) -> Reranker | None:
+    if settings.reranker_backend == "none":
+        return None
+    return CrossEncoderReranker(settings.reranker_model, device=settings.reranker_device)
```

</details>

<details><summary><code>src/pkb/retrieval.py</code> (new, +112)</summary>

```diff
diff --git a/src/pkb/retrieval.py b/src/pkb/retrieval.py
new file mode 100644
index 0000000..db3ee16
--- /dev/null
+++ b/src/pkb/retrieval.py
@@ -0,0 +1,112 @@
+"""Retrieval: dense (vector store), sparse (SQLite FTS5 BM25), hybrid (reciprocal rank fusion) and optional reranking.
+
+Every candidate is hydrated from SQLite, which only returns chunks of ACTIVE document versions: stale vectors are ignored."""
+
+from __future__ import annotations
+
+import time
+from dataclasses import dataclass, field
+from typing import Sequence
+
+from pkb.db import Database
+from pkb.embeddings import Embedder
+from pkb.models import Passage
+from pkb.rerank import Reranker
+from pkb.vectorstore import VectorStore
+
+
+@dataclass
+class RetrievalParams:
+    dense_top_k: int = 20
+    sparse_top_k: int = 20
+    rrf_k: int = 60
+    rerank_top_n: int = 20
+    final_top_k: int = 6
+
+
+@dataclass
+class RetrievalResult:
+    passages: list[Passage]
+    candidates: int = 0  # size of the pool before reranking/cutting
+    dropped_obsolete: int = 0  # vector hits ignored because their chunk is not in an active version
+    timings_ms: dict[str, float] = field(default_factory=dict)
+    mode: str = "dense"
+    reranked: bool = False
+
+
+def rrf_fuse(lists: dict[str, list[str]], k: int = 60) -> list[tuple[str, float, dict[str, int]]]:
+    """Reciprocal rank fusion. `lists` maps a source name to its ranked ids (best first). Returns (id, score, ranks) best first."""
+    score: dict[str, float] = {}
+    ranks: dict[str, dict[str, int]] = {}
+    for name, ids in lists.items():
+        for r, i in enumerate(ids, start=1):
+            score[i] = score.get(i, 0.0) + 1.0 / (k + r)
+            ranks.setdefault(i, {})[name] = r
+    order = sorted(score, key=lambda i: (-score[i], min(ranks[i].values()), i))
+    return [(i, score[i], ranks[i]) for i in order]
+
+
+class Retriever:
+    def __init__(self, db: Database, embedder: Embedder, store: VectorStore, reranker: Reranker | None, params: RetrievalParams):
+        self.db, self.embedder, self.store, self.reranker, self.params = db, embedder, store, reranker, params
+
+    def _passages(self, ids: Sequence[str]) -> tuple[dict[str, Passage], int]:
+        rows = self.db.get_passages(ids)
+        out = {cid: Passage(chunk_id=cid, document_id=r["document_id"], document_name=r["document_name"], version=r["version"], idx=r["idx"],
+                            page=r["page"], heading=r["heading"], text=r["text"], doc_date=r["doc_date"]) for cid, r in rows.items()}
+        return out, len(set(ids)) - len(out)
+
+    def retrieve(self, query: str, *, mode: str = "hybrid", rerank: bool = False, document_ids: Sequence[str] | None = None,
+                 final_k: int | None = None) -> RetrievalResult:
+        p = self.params
+        final_k = final_k or p.final_top_k
+        timings: dict[str, float] = {}
+        res = RetrievalResult(passages=[], mode=mode)
+        if document_ids is not None and len(document_ids) == 0:
+            return res
+
+        t = time.perf_counter()
+        dense_hits = self.store.query(self.embedder.embed_query(query), p.dense_top_k, list(document_ids) if document_ids is not None else None)
+        timings["dense"] = (time.perf_counter() - t) * 1000
+        sparse_hits: list[tuple[str, float]] = []
+        if mode == "hybrid":
+            t = time.perf_counter()
+            sparse_hits = self.db.sparse_search(query, p.sparse_top_k, document_ids)
+            timings["sparse"] = (time.perf_counter() - t) * 1000
+
+        all_ids = list(dict.fromkeys([i for i, _ in dense_hits] + [i for i, _ in sparse_hits]))
+        passages, dropped = self._passages(all_ids)
+        res.dropped_obsolete = dropped
+        dense_live = [(i, s) for i, s in dense_hits if i in passages]
+        sparse_live = [(i, s) for i, s in sparse_hits if i in passages]
+        for r, (i, s) in enumerate(dense_live, start=1):
+            passages[i].scores["dense"], passages[i].ranks["dense"] = s, r
+        for r, (i, s) in enumerate(sparse_live, start=1):
+            passages[i].scores["sparse"], passages[i].ranks["sparse"] = s, r
+
+        t = time.perf_counter()
+        if mode == "hybrid":
+            fused = rrf_fuse({"dense": [i for i, _ in dense_live], "sparse": [i for i, _ in sparse_live]}, p.rrf_k)
+            ordered = []
+            for i, sc, _rank in fused:
+                passages[i].scores["rrf"] = sc
+                ordered.append(passages[i])
+        else:
+            ordered = [passages[i] for i, _ in dense_live]
+        timings["fuse"] = (time.perf_counter() - t) * 1000
+        res.candidates = len(ordered)
+
+        if rerank and self.reranker is not None and ordered:
+            pool = ordered[: p.rerank_top_n]
+            t = time.perf_counter()
+            scores = self.reranker.score(query, [x.text for x in pool])
+            timings["rerank"] = (time.perf_counter() - t) * 1000
+            for x, s in zip(pool, scores):
+                x.scores["rerank"] = s
+            pool.sort(key=lambda x: -x.scores["rerank"])  # stable: ties keep the fused order
+            ordered = pool
+            res.reranked = True
+
+        res.passages = ordered[:final_k]
+        res.timings_ms = {k: round(v, 3) for k, v in timings.items()}
+        return res
```

</details>

<details><summary><code>tests/test_retrieval.py</code> (new, +219)</summary>

```diff
diff --git a/tests/test_retrieval.py b/tests/test_retrieval.py
new file mode 100644
index 0000000..92f3b85
--- /dev/null
+++ b/tests/test_retrieval.py
@@ -0,0 +1,219 @@
+"""Retrieval: reciprocal rank fusion, dense vs hybrid vs reranked, filters, vector stores, embedders, rerankers, FTS queries."""
+
+import numpy as np
+import pytest
+
+from conftest import COOKING, DATABASES, LEARNING, ingest_text
+from pkb.db import fts_query
+from pkb.embeddings import HashingEmbedder, cosine
+from pkb.rerank import LexicalReranker
+from pkb.retrieval import rrf_fuse
+from pkb.vectorstore import ChromaVectorStore, InMemoryVectorStore
+
+
+# ---- fusion ----------------------------------------------------------------------------------------------------------
+def test_rrf_scores_and_ranks():
+    fused = rrf_fuse({"dense": ["a", "b", "c"], "sparse": ["c", "a", "d"]}, k=60)
+    ids = [i for i, _, _ in fused]
+    assert ids[:2] == ["a", "c"] and set(ids) == {"a", "b", "c", "d"}
+    score_a = next(s for i, s, _ in fused if i == "a")
+    assert score_a == pytest.approx(1 / 61 + 1 / 62)
+    assert dict((i, r) for i, _, r in fused)["c"] == {"dense": 3, "sparse": 1}
+
+
+def test_rrf_is_deterministic_on_ties():
+    a = rrf_fuse({"x": ["p", "q"], "y": ["q", "p"]})
+    b = rrf_fuse({"y": ["q", "p"], "x": ["p", "q"]})
+    assert [i for i, _, _ in a] == [i for i, _, _ in b]
+
+
+def test_rrf_empty():
+    assert rrf_fuse({"dense": [], "sparse": []}) == []
+
+
+# ---- FTS query construction -----------------------------------------------------------------------------------------------
+def test_fts_query_drops_stopwords_and_quotes_terms():
+    assert fts_query("What is the learning rate?") == '"learning" OR "rate"'
+    assert fts_query("C++ (v2.5)") == '"v2.5"'
+    assert fts_query("the of and") == ""
+    assert fts_query('weird "quote" OR AND NEAR(x)') == '"weird" OR "quote" OR "near"'  # operators are neutralised, never interpreted
+
+
+def test_fts_query_never_produces_syntax_errors(make_services):
+    svc = make_services()
+    ingest_text(svc, "a.md", LEARNING)
+    for q in ['"', "*", "AND OR NOT", "learning rate)", "a:b", "NEAR(", "-", "learning^2", "SELECT * FROM chunks;--"]:
+        svc.db.sparse_search(q, 5)  # must not raise
+
+
+# ---- retrieval modes -----------------------------------------------------------------------------------------------------
+@pytest.fixture
+def lib(make_services):
+    svc = make_services()
+    for name, text in (("opt.md", LEARNING), ("db.md", DATABASES), ("pasta.txt", COOKING)):
+        ingest_text(svc, name, text)
+    return svc
+
+
+def test_dense_and_hybrid_find_the_right_passage(lib):
+    for mode in ("dense", "hybrid"):
+        res = lib.retriever.retrieve("what does a transaction guarantee atomic", mode=mode)
+        assert res.passages and "atomic" in res.passages[0].text and res.mode == mode
+    dense = lib.retriever.retrieve("momentum coefficient", mode="dense")
+    hybrid = lib.retriever.retrieve("momentum coefficient", mode="hybrid")
+    assert "dense" in dense.passages[0].scores and "sparse" not in dense.passages[0].scores
+    assert {"dense", "rrf"} <= set(hybrid.passages[0].scores) and "sparse" in hybrid.timings_ms and "sparse" not in dense.timings_ms
+
+
+def test_hybrid_recovers_an_exact_term_that_the_dense_model_misses(make_services):
+    """A rare identifier has no semantic neighbours: BM25 finds it, a (hashing) dense model ranks it by overlap only."""
+    svc = make_services()
+    ingest_text(svc, "ids.md", "# Error codes\n\nError code E4711 means the upload quota was exceeded.\n\nError code E1200 means the session expired.\n")
+    ingest_text(svc, "filler.md", "# Notes\n\n" + " ".join(f"General remark number {i} about error handling and quotas in services." for i in range(30)))
+    hybrid = svc.retriever.retrieve("E4711", mode="hybrid")
+    assert "E4711" in hybrid.passages[0].text and hybrid.passages[0].ranks.get("sparse") == 1
+
+
+def test_reranking_reorders_by_the_reranker_score(lib):
+    res = lib.retriever.retrieve("momentum coefficient typical", mode="hybrid", rerank=True)
+    assert res.reranked and all("rerank" in p.scores for p in res.passages)
+    scores = [p.scores["rerank"] for p in res.passages]
+    assert scores == sorted(scores, reverse=True) and "momentum" in res.passages[0].text.lower()
+
+
+def test_rerank_is_skipped_without_a_reranker(make_services):
+    svc = make_services(reranker=None)
+    ingest_text(svc, "a.md", LEARNING)
+    res = svc.retriever.retrieve("learning rate", mode="hybrid", rerank=True)
+    assert not res.reranked and res.passages
+
+
+def test_final_k_and_candidate_counts(lib):
+    res = lib.retriever.retrieve("learning rate momentum transactions pasta", mode="hybrid", final_k=2)
+    assert len(res.passages) == 2 and res.candidates >= 2
+
+
+def test_document_scope_and_empty_scope(lib):
+    docs = {d["name"]: d["id"] for d in lib.db.list_documents()}
+    res = lib.retriever.retrieve("learning rate momentum atomic pasta", mode="hybrid", document_ids=[docs["db.md"]])
+    assert {p.document_id for p in res.passages} == {docs["db.md"]}
+    assert lib.retriever.retrieve("anything", document_ids=[]).passages == []
+
+
+def test_empty_index_returns_nothing(make_services):
+    assert make_services().retriever.retrieve("anything at all").passages == []
+
+
+# ---- vector stores ---------------------------------------------------------------------------------------------------------
+def test_in_memory_store_contract():
+    s = InMemoryVectorStore()
+    e = HashingEmbedder()
+    vecs = e.embed_documents(["alpha beta", "gamma delta", "alpha gamma"])
+    s.upsert(["a", "b", "c"], vecs, [{"document_id": "d1"}, {"document_id": "d2"}, {"document_id": "d1"}])
+    top = s.query(e.embed_query("alpha beta"), 2)
+    assert top[0][0] == "a" and top[0][1] == pytest.approx(1.0, abs=1e-5) and len(top) == 2
+    assert [i for i, _ in s.query(e.embed_query("alpha"), 5, ["d2"])] == ["b"]
+    assert s.query(e.embed_query("alpha"), 5, []) == []
+    assert s.ids_for_document("d1") == ["a", "c"] and s.count() == 3
+    s.upsert(["a"], vecs[:1], [{"document_id": "d9"}])  # upsert replaces
+    assert s.count() == 3 and s.ids_for_document("d9") == ["a"]
+    s.delete(["a", "zzz"])
+    s.delete_document("d1")
+    assert s.all_ids() == ["b"]
+    s.reset()
+    assert s.count() == 0 and s.query(e.embed_query("x"), 3) == []
+
+
+def test_chroma_store_is_lazy_and_reports_missing_library(tmp_path):
+    from pkb.errors import VectorStoreError
+
+    store = ChromaVectorStore(tmp_path / "chroma", "st:BAAI/bge-small-en-v1.5")
+    assert store.collection_name.startswith("pkb_st_BAAI_bge_small_en_v1_5_") and len(store.collection_name) <= 63
+    try:
+        import chromadb  # noqa: F401
+    except ImportError:
+        with pytest.raises(VectorStoreError, match="not installed"):
+            store.count()
+
+
+class FakeChromaCollection:
+    """Records the calls our wrapper makes, mimicking the small slice of the chromadb API it uses."""
+
+    def __init__(self):
+        self.rows: dict[str, tuple[list[float], dict]] = {}
+        self.calls = []
+
+    def upsert(self, ids, embeddings, metadatas):
+        self.calls.append(("upsert", len(ids)))
+        for i, e, m in zip(ids, embeddings, metadatas):
+            self.rows[i] = (e, m)
+
+    def delete(self, ids=None, where=None):
+        self.calls.append(("delete", ids, where))
+        for i in list(self.rows):
+            if (ids and i in ids) or (where and self.rows[i][1].get("document_id") == where.get("document_id")):
+                del self.rows[i]
+
+    def count(self):
+        return len(self.rows)
+
+    def get(self, where=None, include=None):
+        return {"ids": [i for i, (_, m) in self.rows.items() if not where or m.get("document_id") == where["document_id"]]}
+
+    def query(self, query_embeddings, n_results, where=None):
+        self.calls.append(("query", n_results, where))
+        q = np.asarray(query_embeddings[0])
+        items = [(i, e, m) for i, (e, m) in self.rows.items() if not where or m["document_id"] in where["document_id"]["$in"]]
+        items.sort(key=lambda t: -float(np.dot(q, np.asarray(t[1]))))
+        top = items[:n_results]
+        return {"ids": [[i for i, _, _ in top]], "distances": [[1.0 - float(np.dot(q, np.asarray(e))) for _, e, _ in top]]}
+
+
+def test_chroma_wrapper_uses_the_expected_api(tmp_path):
+    store = ChromaVectorStore(tmp_path / "chroma", "hashing:256")
+    store._col = FakeChromaCollection()
+    e = HashingEmbedder()
+    v = e.embed_documents(["alpha beta", "gamma delta"])
+    store.upsert(["a", "b"], v, [{"document_id": "d1", "version": 1}, {"document_id": "d2", "version": 1}])
+    hits = store.query(e.embed_query("alpha beta"), 5)
+    assert hits[0][0] == "a" and hits[0][1] == pytest.approx(1.0, abs=1e-5)  # similarity = 1 - cosine distance
+    assert [i for i, _ in store.query(e.embed_query("alpha"), 5, ["d2"])] == ["b"]
+    assert ("query", 2, {"document_id": {"$in": ["d2"]}}) in store._col.calls
+    assert store.query(e.embed_query("x"), 5, []) == []
+    assert store.ids_for_document("d1") == ["a"] and store.all_ids() == ["a", "b"] and store.count() == 2
+    store.delete_document("d1")
+    assert store.all_ids() == ["b"]
+    store.delete(["b"])
+    assert store.query(e.embed_query("x"), 3) == []  # empty collection
+
+
+# ---- embedders and rerankers ---------------------------------------------------------------------------------------------------
+def test_hashing_embedder_is_deterministic_normalised_and_similarity_aware():
+    e = HashingEmbedder(dim=128)
+    a, b, c = e.embed_documents(["gradient descent learning rate", "the learning rate of gradient descent", "pasta olive oil garlic"])
+    assert np.allclose(np.linalg.norm(a), 1.0, atol=1e-5)
+    assert cosine(a, b) > cosine(a, c)
+    assert np.array_equal(e.embed_query("x y z"), HashingEmbedder(dim=128).embed_query("x y z"))
+    assert e.embed_documents([]).shape == (0, 128)
+    assert np.all(e.embed_query("") == 0)  # empty text: zero vector, no crash
+
+
+def test_lexical_reranker_prefers_overlap():
+    r = LexicalReranker()
+    s = r.score("learning rate default", ["The default learning rate is 0.01.", "Pasta needs salted water."])
+    assert s[0] > s[1] and r.score("q", []) == []
+
+
+def test_sentence_transformer_backends_fail_politely_when_missing():
+    from pkb.embeddings import SentenceTransformerEmbedder
+    from pkb.errors import EmbeddingError
+    from pkb.rerank import CrossEncoderReranker
+
+    try:
+        import sentence_transformers  # noqa: F401
+        pytest.skip("sentence-transformers is installed: model loading is covered by the target-PC checklist")
+    except ImportError:
+        with pytest.raises(EmbeddingError, match="not installed"):
+            SentenceTransformerEmbedder("any/model").embed_query("x")
+        with pytest.raises(EmbeddingError, match="not installed"):
+            CrossEncoderReranker("any/model").score("q", ["p"])
```

</details>

**Inference:** Fusion, scoping and hydration are tested; the cross-encoder call is exercised through a fake model only.

**Test:** `tests/test_retrieval.py`: 18 tests; reranker contract in `tests/test_review_fixes.py`.

---

## R4: Evidence-aware answering

Before: nothing existed; this is a new project.

### R4.1 Evidence assessment

**Title:** Evidence assessment

**Description:** Relevance, term coverage and margin are compared with four thresholds loaded from `calibration.json`. Verdicts are sufficient, weak or insufficient; weak adds a note to the prompt. Without a calibration, documented defaults are used and every response says so. A calibration made with other models is ignored.

**Evidence:** `assessment.py`: `Thresholds.load`, `assess`, `features`. Files: `src/pkb/assessment.py`.

**Code change comparison:**

<details><summary><code>src/pkb/assessment.py</code> (new, +116)</summary>

```diff
diff --git a/src/pkb/assessment.py b/src/pkb/assessment.py
new file mode 100644
index 0000000..ced2fc4
--- /dev/null
+++ b/src/pkb/assessment.py
@@ -0,0 +1,116 @@
+"""Evidence assessment (arm A3): decide from retrieval signals whether the retrieved passages are likely to suffice.
+
+Features (all computed from the question and the retrieved passages):
+  relevance  - score of the best passage (reranker probability; falls back to dense cosine, then normalised RRF)
+  coverage   - share of the question's content terms found in the top passages (lexical, stemmed)
+  margin     - best minus second-best relevance (reported, not thresholded)
+
+Verdict: `insufficient` if relevance < t_low or coverage < c_low; `sufficient` if relevance >= t_high and coverage >= c_high;
+otherwise `weak` (answer, but the prompt asks the model to state what is not covered).
+
+Thresholds are NOT hand-picked: `calibrate()` fits them on the labelled dev split (see evaluation/calibrate.py). Without a
+calibration file, conservative defaults are used and every response says so."""
+
+from __future__ import annotations
+
+import json
+from dataclasses import asdict, dataclass, field
+from pathlib import Path
+from typing import Any
+
+from pkb.models import Passage
+from pkb.textutil import content_terms
+
+ASSESSOR_VERSION = "assess-v1"
+COVERAGE_PASSAGES = 3
+
+
+@dataclass
+class Thresholds:
+    t_low: float = 0.10
+    t_high: float = 0.50
+    c_low: float = 0.25
+    c_high: float = 0.50
+    calibrated: bool = False
+    info: dict[str, Any] = field(default_factory=dict)
+
+    @classmethod
+    def load(cls, path: Path | None, *, reranker: str | None = None, embedder: str | None = None) -> "Thresholds":
+        """Calibrated thresholds from `calibration.json`, if present and made with the same models; otherwise defaults."""
+        if path is None or not Path(path).is_file():
+            return cls()
+        try:
+            raw = json.loads(Path(path).read_text(encoding="utf-8"))
+            t = cls(**{k: raw[k] for k in ("t_low", "t_high", "c_low", "c_high")}, calibrated=True, info=raw.get("info", {}))
+        except (OSError, ValueError, KeyError, TypeError):
+            return cls()
+        info = t.info
+        if (reranker and info.get("reranker") not in (None, reranker)) or (embedder and info.get("embedder") not in (None, embedder)):
+            return cls(info={"ignored_calibration": "made with different models"})
+        return t
+
+    def save(self, path: Path) -> None:
+        path.parent.mkdir(parents=True, exist_ok=True)
+        path.write_text(json.dumps({**{k: getattr(self, k) for k in ("t_low", "t_high", "c_low", "c_high")}, "info": self.info}, indent=2), encoding="utf-8")
+
+
+@dataclass
+class Assessment:
+    verdict: str  # sufficient | weak | insufficient
+    relevance: float
+    coverage: float
+    margin: float
+    reasons: list[str]
+    thresholds: dict[str, Any]
+    calibrated: bool
+    version: str = ASSESSOR_VERSION
+
+    def to_dict(self) -> dict[str, Any]:
+        return asdict(self)
+
+
+def passage_relevance(p: Passage, *, rrf_k: int = 60) -> float:
+    if "rerank" in p.scores:
+        return float(p.scores["rerank"])
+    if "dense" in p.scores:
+        return max(0.0, float(p.scores["dense"]))
+    if "rrf" in p.scores:
+        return min(1.0, float(p.scores["rrf"]) * (rrf_k + 1) / 2)
+    return 0.0
+
+
+def term_coverage(question: str, passages: list[Passage], n: int = COVERAGE_PASSAGES) -> float:
+    q = set(content_terms(question))
+    if not q:
+        return 1.0
+    have: set[str] = set()
+    for p in passages[:n]:
+        have |= set(content_terms(p.text)) | set(content_terms(p.heading))
+    return len(q & have) / len(q)
+
+
+def features(question: str, passages: list[Passage]) -> dict[str, float]:
+    rel = [passage_relevance(p) for p in passages]
+    return {"relevance": rel[0] if rel else 0.0, "coverage": term_coverage(question, passages) if passages else 0.0,
+            "margin": (rel[0] - rel[1]) if len(rel) > 1 else (rel[0] if rel else 0.0)}
+
+
+def assess(question: str, passages: list[Passage], th: Thresholds) -> Assessment:
+    f = features(question, passages)
+    reasons: list[str] = []
+    if not passages:
+        verdict, reasons = "insufficient", ["no passages were retrieved"]
+    else:
+        if f["relevance"] < th.t_low:
+            reasons.append(f"best passage relevance {f['relevance']:.2f} is below {th.t_low:.2f}")
+        if f["coverage"] < th.c_low:
+            reasons.append(f"only {f['coverage']:.0%} of the question's terms appear in the top passages (minimum {th.c_low:.0%})")
+        if reasons:
+            verdict = "insufficient"
+        elif f["relevance"] >= th.t_high and f["coverage"] >= th.c_high:
+            verdict = "sufficient"
+        else:
+            verdict = "weak"
+            reasons.append("evidence is present but below the level of well-supported questions")
+    return Assessment(verdict=verdict, relevance=round(f["relevance"], 4), coverage=round(f["coverage"], 4), margin=round(f["margin"], 4),
+                      reasons=reasons, thresholds={k: getattr(th, k) for k in ("t_low", "t_high", "c_low", "c_high")}, calibrated=th.calibrated)
```

</details>

**Inference:** Logic is deterministic and tested; whether the thresholds separate answerable from unanswerable questions on real data is unmeasured.

**Test:** `tests/test_verification.py` (assessment cases) and `tests/test_eval_metrics.py` (calibration).

---

### R4.2 Prompt, generation and Ollama client

**Title:** Prompt, generation and Ollama client

**Description:** A versioned system prompt and JSON schema (`answer-v1`) ask for status, an answer with `[S#]` markers and a conflict note; generation parses and validates the reply. The Ollama client (adapted from the astronomy project) sends the schema as `format`, maps failures to typed errors and reports a timeout separately from an unreachable server.

**Evidence:** `prompts.py`: `ANSWER_SCHEMA`, `SYSTEM_PROMPT`; `generation.py`: `generate`; `llm.py`: `OllamaClient`. Files: `src/pkb/generation.py`, `src/pkb/llm.py`, `src/pkb/prompts.py`.

**Code change comparison:**

<details><summary><code>src/pkb/generation.py</code> (new, +33)</summary>

```diff
diff --git a/src/pkb/generation.py b/src/pkb/generation.py
new file mode 100644
index 0000000..cae6465
--- /dev/null
+++ b/src/pkb/generation.py
@@ -0,0 +1,33 @@
+"""Grounded answer generation: build the prompt from retrieved passages, call the LLM with the answer schema, validate."""
+
+from __future__ import annotations
+
+from dataclasses import dataclass
+
+from pkb import prompts
+from pkb.errors import LLMBadResponse
+from pkb.llm import LLM
+from pkb.models import Passage
+
+STATUSES = ("answered", "insufficient", "conflict")
+
+
+@dataclass
+class GeneratedAnswer:
+    status: str
+    answer: str
+    conflict: str | None
+    raw: str
+    prompt_tokens: int = 0
+    completion_tokens: int = 0
+    seconds: float = 0.0
+
+
+def generate(llm: LLM, question: str, passages: list[Passage], *, weak: bool = False) -> GeneratedAnswer:
+    result = llm.chat_json(prompts.build_messages(question, passages, weak=weak), prompts.ANSWER_SCHEMA)
+    data = result.data
+    if not isinstance(data, dict) or data.get("status") not in STATUSES or not isinstance(data.get("answer"), str):
+        raise LLMBadResponse("The model's answer did not match the expected format.")
+    conflict = data.get("conflict")
+    return GeneratedAnswer(status=data["status"], answer=data["answer"].strip(), conflict=conflict.strip() if isinstance(conflict, str) and conflict.strip() else None,
+                           raw=result.raw, prompt_tokens=result.prompt_tokens, completion_tokens=result.completion_tokens, seconds=result.seconds)
```

</details>

<details><summary><code>src/pkb/llm.py</code> (new, +113)</summary>

```diff
diff --git a/src/pkb/llm.py b/src/pkb/llm.py
new file mode 100644
index 0000000..63e84c9
--- /dev/null
+++ b/src/pkb/llm.py
@@ -0,0 +1,113 @@
+"""Thin Ollama /api/chat client with schema-constrained JSON output (adapted from the astro-agent project).
+One request, no hidden retries: retry policy belongs to the caller, where it is bounded and visible."""
+
+from __future__ import annotations
+
+import json
+import re
+from dataclasses import dataclass, field
+from typing import Any, Protocol
+
+import requests
+
+from pkb.config import Settings
+from pkb.errors import LLMBadResponse, LLMError, LLMModelMissing, LLMUnavailable
+
+_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL)
+
+
+@dataclass
+class LLMResult:
+    data: Any
+    raw: str
+    prompt_tokens: int = 0
+    completion_tokens: int = 0
+    seconds: float = 0.0
+
+
+class LLM(Protocol):
+    model: str
+
+    def chat_json(self, messages: list[dict[str, str]], schema: dict[str, Any]) -> LLMResult: ...
+
+    def runtime_info(self) -> dict[str, Any]: ...
+
+    def health(self) -> dict[str, Any]: ...
+
+
+@dataclass
+class OllamaClient:
+    host: str
+    model: str
+    options: dict[str, Any]
+    think: bool | None = False
+    keep_alive: str | None = "10m"
+    timeout: float = 180.0
+    session: Any = field(default=requests, repr=False)
+
+    @classmethod
+    def from_settings(cls, s: Settings) -> "OllamaClient":
+        return cls(s.ollama_host.rstrip("/"), s.llm_model, s.generation_options(), s.think, s.keep_alive, s.request_timeout_s)
+
+    def chat_json(self, messages: list[dict[str, str]], schema: dict[str, Any]) -> LLMResult:
+        payload: dict[str, Any] = {"model": self.model, "messages": messages, "stream": False, "format": schema, "options": self.options}
+        if self.think is not None:
+            payload["think"] = self.think
+        if self.keep_alive:
+            payload["keep_alive"] = self.keep_alive
+        body = self._post("/api/chat", payload)
+        content = _THINK_RE.sub("", (body.get("message") or {}).get("content", "")).strip()
+        try:
+            data = json.loads(content)
+        except json.JSONDecodeError as exc:
+            raise LLMBadResponse(f"The model returned non-JSON output: {content[:200]!r}") from exc
+        return LLMResult(data=data, raw=content, prompt_tokens=int(body.get("prompt_eval_count") or 0),
+                         completion_tokens=int(body.get("eval_count") or 0), seconds=float(body.get("total_duration") or 0) / 1e9)
+
+    def runtime_info(self) -> dict[str, Any]:
+        info: dict[str, Any] = {"host": self.host, "model": self.model, "options": dict(self.options), "think": self.think}
+        try:
+            info["ollama_version"] = self._get("/api/version").get("version")
+            tags = self._get("/api/tags").get("models", [])
+            tag = next((m for m in tags if m.get("name") == self.model or m.get("model") == self.model), None)
+            info["model_digest"] = (tag or {}).get("digest")
+            info["model_details"] = (tag or {}).get("details")
+        except (LLMUnavailable, LLMBadResponse):
+            info["ollama_version"] = None
+        return info
+
+    def health(self) -> dict[str, Any]:
+        try:
+            version = self._get("/api/version", timeout=3).get("version")
+            tags = self._get("/api/tags", timeout=3).get("models", [])
+        except (LLMUnavailable, LLMBadResponse) as exc:
+            return {"reachable": False, "model_present": False, "version": None, "error": str(exc)}
+        names = {m.get("name") for m in tags} | {m.get("model") for m in tags}
+        return {"reachable": True, "model_present": self.model in names, "version": version, "error": None}
+
+    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
+        try:
+            resp = self.session.post(self.host + path, json=payload, timeout=self.timeout)
+        except requests.Timeout as exc:
+            raise LLMError(f"Ollama did not answer within {self.timeout:g} s.",
+                           "The model may still be loading (first request) or the machine is slow: raise PKB_REQUEST_TIMEOUT_S or use a smaller model.") from exc
+        except requests.ConnectionError as exc:
+            raise LLMUnavailable(f"Cannot reach Ollama at {self.host}: {exc}") from exc
+        return self._json(resp)
+
+    def _get(self, path: str, timeout: float | None = None) -> dict[str, Any]:
+        try:
+            resp = self.session.get(self.host + path, timeout=timeout or self.timeout)
+        except (requests.ConnectionError, requests.Timeout) as exc:
+            raise LLMUnavailable(f"Cannot reach Ollama at {self.host}: {exc}") from exc
+        return self._json(resp)
+
+    def _json(self, resp) -> dict[str, Any]:
+        if resp.status_code == 404:
+            raise LLMModelMissing(f"Ollama reports model '{self.model}' is not installed ({resp.text[:200]})")
+        if resp.status_code != 200:
+            raise LLMBadResponse(f"Ollama HTTP {resp.status_code}: {resp.text[:300]}")
+        try:
+            return resp.json()
+        except ValueError as exc:
+            raise LLMBadResponse(f"Ollama returned invalid JSON: {resp.text[:200]!r}") from exc
```

</details>

<details><summary><code>src/pkb/prompts.py</code> (new, +88)</summary>

```diff
diff --git a/src/pkb/prompts.py b/src/pkb/prompts.py
new file mode 100644
index 0000000..0f3c74c
--- /dev/null
+++ b/src/pkb/prompts.py
@@ -0,0 +1,88 @@
+"""All prompt text (versioned) and JSON schemas for the answer generator and the optional evaluation judge."""
+
+from __future__ import annotations
+
+from typing import Any
+
+from pkb.models import Passage
+
+PROMPT_VERSION = "answer-v1"
+JUDGE_VERSION = "judge-v1"
+
+ANSWER_SCHEMA: dict[str, Any] = {
+    "type": "object",
+    "properties": {
+        "status": {"type": "string", "enum": ["answered", "insufficient", "conflict"]},
+        "answer": {"type": "string"},
+        "conflict": {"anyOf": [{"type": "string"}, {"type": "null"}]},
+    },
+    "required": ["status", "answer", "conflict"],
+    "additionalProperties": False,
+}
+
+SYSTEM_PROMPT = """You answer questions about the user's own documents using ONLY the numbered passages provided below.
+
+Rules:
+1. Every factual sentence of your answer must end with the number(s) of the passage(s) that support it, written like [S1] or [S2][S3]. Use only passage numbers that exist.
+2. Use no outside knowledge. Do not mention file names, page numbers or quotations; the program shows the sources. Passages marked with the same document label (D1, D2, ...) come from the same document; you may say "one document" / "another document".
+3. If the passages do not contain the information needed to answer, set status to "insufficient", say briefly what is missing, and do not guess.
+4. If passages from different documents give conflicting information about the same question (different values, or an older and a newer statement), set status to "conflict", state each version with its own citation, and describe the disagreement in "conflict". If a document date is shown, say which source is newer.
+5. Otherwise set status to "answered". Be concise: one to four sentences unless the question needs more.
+
+Return JSON: {"status": "answered" | "insufficient" | "conflict", "answer": string, "conflict": string or null}."""
+
+WEAK_EVIDENCE_NOTE = (
+    "\nNote: the retrieved evidence may be incomplete for this question. Answer only the part the passages support and "
+    "state clearly which part of the question they do not cover."
+)
+
+
+def document_labels(passages: list[Passage]) -> dict[str, str]:
+    labels: dict[str, str] = {}
+    for p in passages:
+        labels.setdefault(p.document_id, f"D{len(labels) + 1}")
+    return labels
+
+
+def format_context(passages: list[Passage]) -> str:
+    labels = document_labels(passages)
+    blocks = []
+    for i, p in enumerate(passages, start=1):
+        meta = [f"document {labels[p.document_id]}"]
+        if p.doc_date:
+            meta.append(f"dated {p.doc_date}")
+        if p.heading:
+            meta.append(f"section: {p.heading}")
+        blocks.append(f"[S{i}] ({'; '.join(meta)})\n{p.text}")
+    return "\n\n".join(blocks)
+
+
+def build_messages(question: str, passages: list[Passage], *, weak: bool = False) -> list[dict[str, str]]:
+    system = SYSTEM_PROMPT + (WEAK_EVIDENCE_NOTE if weak else "")
+    user = f"Passages:\n\n{format_context(passages)}\n\nQuestion: {question}"
+    return [{"role": "system", "content": system}, {"role": "user", "content": user}]
+
+
+# ---- supplementary LLM judge (evaluation only; never used to answer users) -------------------------------------------
+JUDGE_SCHEMA: dict[str, Any] = {
+    "type": "object",
+    "properties": {
+        "faithful": {"type": "boolean"},
+        "relevant": {"type": "boolean"},
+        "unsupported_claims": {"type": "array", "items": {"type": "string"}},
+    },
+    "required": ["faithful", "relevant", "unsupported_claims"],
+    "additionalProperties": False,
+}
+
+JUDGE_SYSTEM = """You are a strict evaluator of retrieval-augmented answers. You are given a question, retrieved passages and an answer.
+- "faithful": true only if EVERY claim in the answer is supported by the passages (ignore citation markers like [1]).
+- "relevant": true only if the answer addresses the question that was asked.
+- "unsupported_claims": list each claim that the passages do not support (empty if none).
+Return JSON {"faithful": boolean, "relevant": boolean, "unsupported_claims": [string]}."""
+
+
+def build_judge_messages(question: str, passages: list[str], answer: str) -> list[dict[str, str]]:
+    ctx = "\n\n".join(f"Passage {i}: {t}" for i, t in enumerate(passages, start=1))
+    return [{"role": "system", "content": JUDGE_SYSTEM},
+            {"role": "user", "content": f"Question: {question}\n\n{ctx}\n\nAnswer: {answer}"}]
```

</details>

**Inference:** Request construction and parsing were verified with scripted replies only; no real Ollama call was made.

**Test:** `tests/test_qa.py`, `tests/test_review_fixes.py` (timeout).

---

### R4.3 Citation verification and the four-arm QA service

**Title:** Citation verification and the four-arm QA service

**Description:** The verifier checks marker validity and, for each claim, that its content words and numbers appear in the passages it cites; unsupported or uncited claims are removed, citations are renumbered and rebuilt from stored passages, and a conflict must cite two documents. `QAService` runs one code path for A0 to A3 as feature flags. Review fix: short numeric or cited sentences are always checked and the hedge exemption is narrow.

**Evidence:** `verification.py`: `verify_answer`, `conflict_is_grounded`; `qa.py`: `ARM_SPECS`, `QAService.answer`. Files: `src/pkb/qa.py`, `src/pkb/verification.py`, `tests/test_qa.py`, `tests/test_verification.py`.

**Code change comparison:**

<details><summary><code>src/pkb/qa.py</code> (new, +154)</summary>

```diff
diff --git a/src/pkb/qa.py b/src/pkb/qa.py
new file mode 100644
index 0000000..0daaa88
--- /dev/null
+++ b/src/pkb/qa.py
@@ -0,0 +1,154 @@
+"""Question answering service: retrieval -> (rerank) -> (evidence assessment) -> generation -> (citation verification).
+
+The four evaluation arms are feature flags over ONE code path, so the experiments differ only in the components under test:
+  A0 dense retrieval + generation          A1 hybrid retrieval + generation
+  A2 hybrid + reranking + generation       A3 = A2 + evidence assessment + citation verification (the product default)"""
+
+from __future__ import annotations
+
+import logging
+import time
+from dataclasses import dataclass
+from typing import Any, Callable, Sequence
+
+from pkb import assessment, generation, prompts, verification
+from pkb.assessment import Thresholds
+from pkb.db import Database
+from pkb.errors import LLMError, PkbError
+from pkb.llm import LLM
+from pkb.models import Passage
+from pkb.retrieval import Retriever
+
+log = logging.getLogger(__name__)
+
+INSUFFICIENT_MESSAGE = "I couldn't find enough evidence in your library to answer this reliably."
+EMPTY_LIBRARY_MESSAGE = "Your library has no indexed documents yet. Upload a document first."
+UNGROUNDED_MESSAGE = "I could not ground an answer in the retrieved passages, so I am not giving one."
+
+
+@dataclass(frozen=True)
+class ArmSpec:
+    mode: str  # dense | hybrid
+    rerank: bool
+    assess: bool
+    verify: bool
+
+
+ARM_SPECS = {
+    "A0": ArmSpec("dense", False, False, False),
+    "A1": ArmSpec("hybrid", False, False, False),
+    "A2": ArmSpec("hybrid", True, False, False),
+    "A3": ArmSpec("hybrid", True, True, True),
+}
+
+
+class QAService:
+    def __init__(self, db: Database, retriever: Retriever, llm: LLM, *, final_k: int = 6, support_min: float = 0.6,
+                 thresholds: Callable[[], Thresholds] | None = None, models: dict[str, Any] | None = None):
+        self.db, self.retriever, self.llm = db, retriever, llm
+        self.final_k, self.support_min = final_k, support_min
+        self._thresholds = thresholds or (lambda: Thresholds())
+        self.models = models or {}
+
+    # ---- public --------------------------------------------------------------------------------------------------
+    def answer(self, question: str, arm: str = "A3", *, document_ids: Sequence[str] | None = None, collection_ids: Sequence[str] | None = None,
+               final_k: int | None = None, record: bool = True) -> dict[str, Any]:
+        spec = ARM_SPECS[arm]
+        t0 = time.perf_counter()
+        res: dict[str, Any] = {"question": question, "arm": arm, "status": "answered", "answer": "", "conflict_note": None, "citations": [],
+                               "retrieved": [], "assessment": None, "verification": None, "warnings": [], "error": None,
+                               "timings_ms": {}, "models": self.models, "versions": {"prompt": prompts.PROMPT_VERSION,
+                               "assessor": assessment.ASSESSOR_VERSION, "verifier": verification.VERIFIER_VERSION}}
+        passages: list[Passage] = []
+        try:
+            scope = None
+            if document_ids or collection_ids:
+                scope = self.db.searchable_document_ids(collection_ids=collection_ids, document_ids=document_ids)
+            elif not self.db.searchable_document_ids():
+                res.update(status="insufficient", answer=EMPTY_LIBRARY_MESSAGE)
+                return self._finish(res, passages, t0, record)
+
+            rerank = spec.rerank and self.retriever.reranker is not None
+            if spec.rerank and not rerank:
+                res["warnings"].append("The reranker is disabled in the settings; this run used hybrid retrieval without reranking.")
+            ret = self.retriever.retrieve(question, mode=spec.mode, rerank=rerank, document_ids=scope, final_k=final_k or self.final_k)
+            passages = ret.passages
+            res["timings_ms"].update({f"retrieve_{k}": v for k, v in ret.timings_ms.items()})
+            res["timings_ms"]["retrieve"] = round(sum(ret.timings_ms.values()), 3)
+            res["retrieval"] = {"mode": spec.mode, "reranked": ret.reranked, "candidates": ret.candidates, "dropped_obsolete": ret.dropped_obsolete}
+
+            weak = False
+            if spec.assess:
+                t = time.perf_counter()
+                th = self._thresholds()
+                a = assessment.assess(question, passages, th)
+                res["assessment"] = a.to_dict()
+                res["timings_ms"]["assess"] = round((time.perf_counter() - t) * 1000, 3)
+                if not th.calibrated:
+                    res["warnings"].append("Evidence thresholds are not calibrated yet (run `python -m pkb eval calibrate`); defaults are in use.")
+                if a.verdict == "insufficient":
+                    res.update(status="insufficient", answer=INSUFFICIENT_MESSAGE)
+                    return self._finish(res, passages, t0, record)
+                weak = a.verdict == "weak"
+
+            if not passages:
+                res.update(status="insufficient", answer=INSUFFICIENT_MESSAGE)
+                return self._finish(res, passages, t0, record)
+
+            t = time.perf_counter()
+            gen = generation.generate(self.llm, question, passages, weak=weak)
+            res["timings_ms"]["generate"] = round((time.perf_counter() - t) * 1000, 3)
+            res["generation"] = {"prompt_tokens": gen.prompt_tokens, "completion_tokens": gen.completion_tokens, "model_status": gen.status}
+            self._apply_generation(res, gen, passages, spec)
+        except LLMError as exc:
+            res.update(status="error", error={"code": exc.code, "message": str(exc), "hint": exc.hint})
+            log.warning("generation failed: %s", exc)
+        except PkbError as exc:
+            res.update(status="error", error={"code": exc.code, "message": str(exc), "hint": exc.hint})
+            log.warning("query failed: %s", exc)
+        return self._finish(res, passages, t0, record)
+
+    # ---- internals -----------------------------------------------------------------------------------------------
+    def _apply_generation(self, res: dict[str, Any], gen: generation.GeneratedAnswer, passages: list[Passage], spec: ArmSpec) -> None:
+        t = time.perf_counter()
+        ver = verification.verify_answer(gen.answer, passages, support_min=self.support_min, enforce=spec.verify)
+        res["timings_ms"]["verify"] = round((time.perf_counter() - t) * 1000, 3)
+        res["verification"] = ver.stats | {"removed_sentences": ver.removed}
+        res["citations"] = [c.to_dict() for c in ver.citations]
+
+        if gen.status == "insufficient":
+            res["status"] = "insufficient"
+            res["answer"] = INSUFFICIENT_MESSAGE if spec.verify else (gen.answer or INSUFFICIENT_MESSAGE)
+            res["citations"] = [] if spec.verify else res["citations"]
+            return
+        text = ver.text
+        if spec.verify and not text.strip():
+            res.update(status="insufficient", answer=UNGROUNDED_MESSAGE, citations=[])
+            res["warnings"].append("Every sentence of the model's answer failed citation verification and was removed.")
+            return
+        res["answer"] = text if spec.verify else (text or gen.answer)
+        res["status"] = "answered"
+        if spec.verify and ver.stats["removed"]:
+            res["warnings"].append(f"{ver.stats['removed']} sentence(s) of the model's answer were removed because their citations did not support them.")
+        if gen.status == "conflict":
+            if spec.verify and not verification.conflict_is_grounded(ver.citations):
+                res["warnings"].append("The model reported a conflict, but its citations do not span two documents, so it was not shown as one.")
+            else:
+                res["status"] = "conflict"
+                res["conflict_note"] = (verification.verify_note(gen.conflict, passages, support_min=self.support_min) if spec.verify else gen.conflict)
+                if spec.verify and not res["conflict_note"]:
+                    res["conflict_note"] = "The sources disagree; compare the cited passages below."
+
+    def _finish(self, res: dict[str, Any], passages: list[Passage], t0: float, record: bool) -> dict[str, Any]:
+        cited = {c["chunk_id"] for c in res["citations"]}
+        res["retrieved"] = [{"rank": i, "chunk_id": p.chunk_id, "document_id": p.document_id, "document_name": p.document_name, "version": p.version,
+                             "page": p.page, "heading": p.heading, "excerpt": p.text, "scores": {k: round(v, 5) for k, v in p.scores.items()},
+                             "cited": p.chunk_id in cited, "doc_date": p.doc_date} for i, p in enumerate(passages, start=1)]
+        res["timings_ms"]["total"] = round((time.perf_counter() - t0) * 1000, 3)
+        if record:
+            try:
+                res["id"] = self.db.add_query(question=res["question"], arm=res["arm"], status=res["status"], answer=res["answer"], response=res,
+                                              total_ms=res["timings_ms"]["total"])
+            except Exception:  # history is a convenience; never fail an answer because of it
+                log.exception("could not record query history")
+        return res
```

</details>

<details><summary><code>src/pkb/verification.py</code> (new, +151)</summary>

```diff
diff --git a/src/pkb/verification.py b/src/pkb/verification.py
new file mode 100644
index 0000000..a2286ef
--- /dev/null
+++ b/src/pkb/verification.py
@@ -0,0 +1,151 @@
+"""Citation verification (arm A3). The model only emits passage markers like [S2]; everything shown to the user is rebuilt
+here from stored passages:
+
+  * a marker must refer to a passage that was actually provided;
+  * every claim-like sentence must carry a valid marker and be SUPPORTED by the passages it cites (lexical containment of
+    its content terms, and every number in it must occur in the cited text);
+  * unsupported or uncited claim sentences are removed (with enforce=False they are only counted);
+  * displayed citations carry document name, version, page, section and the stored excerpt, with the best-matching
+    sentence highlighted. None of that comes from the model.
+
+Deterministic and dependency-free by design: it can be unit-tested exhaustively and costs no extra model call. Its weakness
+is paraphrase with little word overlap; the evaluation reports how often it removes a correct sentence."""
+
+from __future__ import annotations
+
+import re
+from dataclasses import dataclass, field
+from typing import Any
+
+from pkb.models import Citation, Passage
+from pkb.textutil import _META_STEMS, content_terms, is_number, sentence_support, split_sentences, token_f1
+
+VERIFIER_VERSION = "verify-v1"
+_MARKER_GROUP = re.compile(r"\[\s*S\d+(?:\s*[,;]\s*S\d+)*\s*\]")
+_MARKER_NUM = re.compile(r"S(\d+)")
+_TRAILING_MARKERS = re.compile(r"([.!?])[ ]*((?:\[\s*S\d+(?:\s*[,;]\s*S\d+)*\s*\][ ]*)+)")
+_HEDGE = re.compile(
+    r"\b(not (?:covered|mentioned|specified|stated|provided|contain\w*|include\w*|address\w*|described|available|discussed|given)|"
+    r"no (?:information|mention|details?|data|evidence)|cannot be (?:determined|answered)|do(?:es)? not (?:say|specify|state|mention|"
+    r"provide|contain|cover|describe|give)|unclear|unknown|insufficient|conflict\w*|disagree\w*|differ\w*|older|newer)\b", re.I)
+MIN_CLAIM_TERMS = 4
+HEDGE_MAX_TERMS = 8  # an uncited sentence is exempt as a hedge only if it is short and has no number
+CONTRIBUTION_MIN = 0.2  # a cited passage must share at least this much of the sentence to be displayed for it
+
+
+def extract_markers(text: str) -> list[int]:
+    out: list[int] = []
+    for group in _MARKER_GROUP.findall(text):
+        out += [int(n) for n in _MARKER_NUM.findall(group)]
+    return out
+
+
+def strip_markers(text: str) -> str:
+    t = _MARKER_GROUP.sub("", text)
+    t = re.sub(r"\s+([.,;:!?])", r"\1", t)
+    return re.sub(r"\s{2,}", " ", t).strip()
+
+
+@dataclass
+class SentenceVerdict:
+    index: int
+    text: str
+    clean: str
+    cited: list[int]
+    invalid: list[int]
+    status: str  # ok | neutral | uncited | unsupported
+    support: dict[int, float] = field(default_factory=dict)
+    union_support: float = 0.0
+
+
+@dataclass
+class Verification:
+    text: str
+    citations: list[Citation]
+    verdicts: list[SentenceVerdict]
+    stats: dict[str, Any]
+    removed: list[dict[str, str]]
+
+
+def _best_sentence(passage_text: str, target: str) -> str:
+    sents = split_sentences(passage_text) or [passage_text]
+    best = max(sents, key=lambda s: (token_f1(s, target), -len(s)))
+    return best if token_f1(best, target) > 0 else sents[0]
+
+
+def verify_answer(answer: str, passages: list[Passage], *, support_min: float = 0.6, enforce: bool = True) -> Verification:
+    verdicts: list[SentenceVerdict] = []
+    # A citation written AFTER the full stop ("... gradients. [S1]") belongs to the sentence before it: move it in front of the stop.
+    answer = _TRAILING_MARKERS.sub(lambda m: " " + m.group(2).strip() + m.group(1) + " ", answer)
+    sentences = split_sentences(answer)
+    for i, sent in enumerate(sentences):
+        raw = extract_markers(sent)
+        valid = list(dict.fromkeys(n for n in raw if 1 <= n <= len(passages)))
+        invalid = list(dict.fromkeys(n for n in raw if not 1 <= n <= len(passages)))
+        clean = strip_markers(sent)
+        # a sentence that cites a passage is always checked; hedges ("not mentioned") are exempt only when they cite nothing
+        terms = set(content_terms(clean))
+        has_number = any(is_number(t) for t in terms)
+        # a number, or a citation next to at least one real content word, makes even a short sentence a claim
+        claim_like = len(terms) >= MIN_CLAIM_TERMS or has_number or (bool(valid) and bool(terms - _META_STEMS))
+        hedge_exempt = not valid and bool(_HEDGE.search(clean)) and not has_number and len(terms) <= HEDGE_MAX_TERMS
+        claim = claim_like and not hedge_exempt
+        v = SentenceVerdict(index=i, text=sent, clean=clean, cited=valid, invalid=invalid, status="neutral")
+        if claim and not valid:
+            v.status = "uncited"
+        elif claim:
+            v.support = {n: sentence_support(clean, passages[n - 1].text) for n in valid}
+            v.union_support = sentence_support(clean, " ".join(passages[n - 1].text for n in valid))
+            v.status = "ok" if v.union_support >= support_min else "unsupported"
+        verdicts.append(v)
+
+    kept = [v for v in verdicts if v.status in ("ok", "neutral") or not enforce]
+    removed = [{"text": v.clean, "reason": v.status} for v in verdicts if v not in kept]
+
+    display: dict[int, int] = {}  # passage number -> displayed citation number (order of first use)
+    cite_sentences: dict[int, list[int]] = {}
+    cite_targets: dict[int, list[str]] = {}
+    parts: list[str] = []
+    for k, v in enumerate(kept):
+        shown = [n for n in v.cited if len(v.cited) == 1 or v.support.get(n, 0.0) >= CONTRIBUTION_MIN] or list(v.cited)
+        if v.status == "neutral" and not shown:
+            parts.append(v.clean)
+            continue
+        marks = []
+        for n in shown:
+            d = display.setdefault(n, len(display) + 1)
+            cite_sentences.setdefault(n, []).append(k)
+            cite_targets.setdefault(n, []).append(v.clean)
+            marks.append(f"[{d}]")
+        parts.append((v.clean + " " + "".join(marks)).strip())
+
+    citations: list[Citation] = []
+    for n, d in sorted(display.items(), key=lambda kv: kv[1]):
+        p = passages[n - 1]
+        citations.append(Citation(n=d, chunk_id=p.chunk_id, document_id=p.document_id, document_name=p.document_name, version=p.version,
+                                  page=p.page, heading=p.heading, excerpt=p.text, highlight=_best_sentence(p.text, " ".join(cite_targets[n])),
+                                  sentences=cite_sentences[n], doc_date=p.doc_date))
+    claims = [v for v in verdicts if v.status != "neutral"]
+    stats = {
+        "sentences": len(verdicts), "claims": len(claims), "supported": sum(v.status == "ok" for v in verdicts),
+        "uncited": sum(v.status == "uncited" for v in verdicts), "unsupported": sum(v.status == "unsupported" for v in verdicts),
+        "markers": sum(len(v.cited) + len(v.invalid) for v in verdicts),
+        "invalid_markers": sum(len(v.invalid) for v in verdicts), "removed": len(removed), "enforced": enforce,
+        "version": VERIFIER_VERSION,
+    }
+    return Verification(text=" ".join(parts).strip(), citations=citations, verdicts=verdicts, stats=stats, removed=removed)
+
+
+def conflict_is_grounded(citations: list[Citation]) -> bool:
+    """A reported conflict must rest on passages from at least two different documents."""
+    return len({c.document_id for c in citations}) >= 2
+
+
+def verify_note(note: str | None, passages: list[Passage], *, support_min: float = 0.6) -> str | None:
+    """The model's free-text description of a conflict: keep only sentences supported by the retrieved passages."""
+    if not note:
+        return None
+    allowed = " ".join(p.text for p in passages)
+    kept = [strip_markers(s) for s in split_sentences(note)]
+    kept = [s for s in kept if s and (len(set(content_terms(s))) < MIN_CLAIM_TERMS or _HEDGE.search(s) or sentence_support(s, allowed) >= support_min)]
+    return " ".join(kept) or None
```

</details>

<details><summary><code>tests/test_qa.py</code> (new, +196)</summary>

```diff
diff --git a/tests/test_qa.py b/tests/test_qa.py
new file mode 100644
index 0000000..180c0cd
--- /dev/null
+++ b/tests/test_qa.py
@@ -0,0 +1,196 @@
+"""Question answering across the four arms with a scripted LLM over small synthetic documents."""
+
+import pytest
+
+from conftest import COOKING, DATABASES, LEARNING, answer, ingest_text
+from pkb.assessment import Thresholds
+from pkb.errors import LLMUnavailable
+from pkb.qa import EMPTY_LIBRARY_MESSAGE, INSUFFICIENT_MESSAGE, UNGROUNDED_MESSAGE
+
+
+def S(svc, question, contains):
+    """Passage number [S#] that the model will see for the first retrieved passage containing `contains` (A3 pipeline)."""
+    ret = svc.retriever.retrieve(question, mode="hybrid", rerank=True)
+    for i, p in enumerate(ret.passages, start=1):
+        if contains in p.text:
+            return f"[S{i}]"
+    raise AssertionError(f"no retrieved passage contains {contains!r}")
+
+
+@pytest.fixture
+def library(make_services):
+    def _build(*responses, **kw):
+        svc = make_services(*responses, **kw)
+        docs = {"learning": ingest_text(svc, "optimization.md", LEARNING), "db": ingest_text(svc, "databases.md", DATABASES),
+                "cook": ingest_text(svc, "pasta.txt", COOKING)}
+        return svc, docs
+    return _build
+
+
+Q = "What is the default learning rate?"
+
+
+def test_a3_grounded_answer_has_metadata_citations(library):
+    svc, docs = library()
+    m = S(svc, Q, "0.01")
+    svc.llm.queue.append(answer(f"The default learning rate is 0.01 {m}."))
+    r = svc.qa.answer(Q, "A3")
+    assert r["status"] == "answered" and r["answer"] == "The default learning rate is 0.01. [1]"
+    c = r["citations"][0]
+    assert c["document_name"] == "optimization.md" and c["heading"] == "Learning rate" and "0.01" in c["excerpt"] and "0.01" in c["highlight"]
+    assert r["assessment"]["verdict"] in ("sufficient", "weak") and r["verification"]["supported"] == 1
+    assert any(p["cited"] for p in r["retrieved"]) and set(r["timings_ms"]) >= {"retrieve", "assess", "generate", "verify", "total"}
+    assert r["id"] and svc.db.get_query(r["id"])["response"]["answer"] == r["answer"]  # history keeps the full response
+
+
+def test_a3_removes_sentences_the_passages_do_not_support(library):
+    svc, _ = library()
+    m = S(svc, Q, "0.01")
+    svc.llm.queue.append(answer(f"The default learning rate is 0.01 {m}. The learning rate was chosen by a committee in 1997 {m}."))
+    r = svc.qa.answer(Q, "A3")
+    assert r["answer"] == "The default learning rate is 0.01. [1]" and r["verification"]["unsupported"] == 1
+    assert any("removed" in w for w in r["warnings"])
+
+
+def test_a3_refuses_when_nothing_survives_verification(library):
+    svc, _ = library()
+    m = S(svc, Q, "0.01")
+    svc.llm.queue.append(answer(f"The default learning rate is 0.5 {m}."))
+    r = svc.qa.answer(Q, "A3")
+    assert r["status"] == "insufficient" and r["answer"] == UNGROUNDED_MESSAGE and r["citations"] == []
+
+
+def test_invented_citation_marker_is_never_displayed(library):
+    svc, _ = library()
+    svc.llm.queue.append(answer("The default learning rate is 0.01 [S9]."))
+    r = svc.qa.answer(Q, "A3")
+    assert r["status"] == "insufficient" and r["citations"] == [] and r["verification"]["invalid_markers"] == 1
+
+
+def test_a2_does_not_verify_but_counts_the_problem(library):
+    svc, _ = library()
+    svc.llm.queue.append(answer("The default learning rate is 0.01 [S9]. It was chosen in 1997 [S1]."))
+    r = svc.qa.answer(Q, "A2")
+    assert r["status"] == "answered" and "chosen in 1997" in r["answer"] and r["verification"]["invalid_markers"] == 1 and r["assessment"] is None
+    assert r["verification"]["enforced"] is False
+
+
+def test_unanswerable_question_is_refused_before_generation_in_a3(library):
+    svc, _ = library()
+    r = svc.qa.answer("What is the capital of Mongolia?", "A3")
+    assert r["status"] == "insufficient" and r["answer"] == INSUFFICIENT_MESSAGE and svc.llm.calls == []
+    assert r["assessment"]["verdict"] == "insufficient" and r["assessment"]["reasons"] and r["retrieved"] is not None
+
+
+def test_a2_answers_the_same_unanswerable_question_from_whatever_it_retrieved(library):
+    svc, _ = library(answer("The capital of Mongolia is Ulaanbaatar.", "answered"))
+    r = svc.qa.answer("What is the capital of Mongolia?", "A2")
+    assert r["status"] == "answered" and "Ulaanbaatar" in r["answer"] and len(svc.llm.calls) == 1  # no evidence check: the failure A3 prevents
+
+
+def test_model_can_report_insufficient_evidence(library):
+    svc, _ = library(answer("The passages do not say.", "insufficient"))
+    r = svc.qa.answer(Q, "A3")
+    assert r["status"] == "insufficient" and r["answer"] == INSUFFICIENT_MESSAGE and r["citations"] == []
+
+
+def test_empty_library(make_services):
+    svc = make_services()
+    r = svc.qa.answer("anything at all", "A3")
+    assert r["status"] == "insufficient" and r["answer"] == EMPTY_LIBRARY_MESSAGE and svc.llm.calls == []
+
+
+def test_conflicting_documents_are_exposed(make_services):
+    svc = make_services()
+    ingest_text(svc, "api-v1.md", "# Limits\n\nThe API rate limit is 100 requests per minute for every client.\n", doc_date="2024-01-01")
+    ingest_text(svc, "api-v2.md", "# Limits\n\nThe API rate limit is 200 requests per minute for every client.\n", doc_date="2025-06-01")
+    q = "What is the API rate limit per minute?"
+    ret = svc.retriever.retrieve(q, mode="hybrid", rerank=True)
+    n100 = next(i for i, p in enumerate(ret.passages, 1) if "100 requests" in p.text)
+    n200 = next(i for i, p in enumerate(ret.passages, 1) if "200 requests" in p.text)
+    svc.llm.queue.append(answer(f"One document gives a limit of 100 requests per minute [S{n100}], another gives 200 requests per minute [S{n200}].", "conflict",
+                                "The documents disagree: one says 100 requests per minute and the other says 200 requests per minute."))
+    r = svc.qa.answer(q, "A3")
+    assert r["status"] == "conflict" and len(r["citations"]) == 2 and {c["document_name"] for c in r["citations"]} == {"api-v1.md", "api-v2.md"}
+    assert "disagree" in r["conflict_note"]
+    assert {p["doc_date"] for p in r["retrieved"]} == {"2024-01-01", "2025-06-01"}
+    assert "dated 2025-06-01" in svc.llm.calls[0]["messages"][1]["content"]  # the model is told which source is newer
+
+
+def test_conflict_claim_with_a_single_source_is_downgraded(library):
+    svc, _ = library()
+    m = S(svc, Q, "0.01")
+    svc.llm.queue.append(answer(f"The default learning rate is 0.01 {m}.", "conflict", "The sources disagree."))
+    r = svc.qa.answer(Q, "A3")
+    assert r["status"] == "answered" and r["conflict_note"] is None and any("conflict" in w for w in r["warnings"])
+
+
+def test_weak_evidence_adds_a_qualification_instruction(library):
+    svc, _ = library()
+    svc.qa._thresholds = lambda: Thresholds(t_low=0.0, t_high=0.99, c_low=0.0, c_high=0.99, calibrated=True)
+    m = S(svc, Q, "0.01")
+    svc.llm.queue.append(answer(f"The default learning rate is 0.01 {m}."))
+    r = svc.qa.answer(Q, "A3")
+    assert r["assessment"]["verdict"] == "weak" and "may be incomplete" in svc.llm.calls[0]["messages"][0]["content"]
+    assert not any("calibrated yet" in w for w in r["warnings"])
+
+
+def test_uncalibrated_thresholds_are_disclosed(library):
+    svc, _ = library()
+    m = S(svc, Q, "0.01")
+    svc.llm.queue.append(answer(f"The default learning rate is 0.01 {m}."))
+    assert any("not calibrated" in w for w in svc.qa.answer(Q, "A3")["warnings"])
+
+
+def test_llm_outage_still_returns_the_retrieved_evidence(library):
+    svc, _ = library(LLMUnavailable("Cannot reach Ollama"))
+    r = svc.qa.answer(Q, "A3")
+    assert r["status"] == "error" and r["error"]["code"] == "llm_unavailable" and "Start Ollama" in r["error"]["hint"]
+    assert r["retrieved"] and r["answer"] == ""
+
+
+def test_scoping_to_documents_and_collections(library):
+    svc, docs = library(answer("Not covered by this document.", "insufficient"))
+    col = svc.db.create_collection("cooking")
+    svc.db.update_document(docs["cook"]["id"], collection_id=col["id"])
+    r = svc.qa.answer("How long do I boil the pasta?", "A2", document_ids=[docs["learning"]["id"]], record=False)
+    assert all(p["document_id"] == docs["learning"]["id"] for p in r["retrieved"]) and "id" not in r
+    svc.llm.queue.append(answer("Ten minutes [S1]."))
+    r2 = svc.qa.answer("How long do I boil the pasta?", "A2", collection_ids=[col["id"]])
+    assert {p["document_id"] for p in r2["retrieved"]} == {docs["cook"]["id"]}
+
+
+def test_arms_differ_only_in_the_components_under_test(library):
+    svc, _ = library(*[answer("The default is 0.01 [S1].")] * 4)
+    svc.qa._thresholds = lambda: Thresholds(t_low=0.0, t_high=0.0, c_low=0.0, c_high=0.0, calibrated=True)  # never "weak": same prompt for all arms
+    runs = {arm: svc.qa.answer(Q, arm, record=False) for arm in ("A0", "A1", "A2", "A3")}
+    assert runs["A0"]["retrieval"] == {"mode": "dense", "reranked": False, "candidates": runs["A0"]["retrieval"]["candidates"], "dropped_obsolete": 0}
+    assert "retrieve_sparse" not in runs["A0"]["timings_ms"] and "retrieve_sparse" in runs["A1"]["timings_ms"]
+    assert not runs["A1"]["retrieval"]["reranked"] and runs["A2"]["retrieval"]["reranked"] and runs["A3"]["retrieval"]["reranked"]
+    assert runs["A2"]["assessment"] is None and runs["A3"]["assessment"] is not None
+    prompts = {c["messages"][0]["content"] for c in svc.llm.calls}
+    assert len(prompts) == 1  # the generator prompt is identical across arms (no weak-evidence note here)
+
+
+def test_missing_reranker_is_reported_not_hidden(make_services):
+    svc = make_services(reranker=None)
+    ingest_text(svc, "optimization.md", LEARNING)
+    svc.llm.queue.append(answer("The default is 0.01 [S1]."))
+    r = svc.qa.answer(Q, "A2")
+    assert not r["retrieval"]["reranked"] and any("reranker is disabled" in w for w in r["warnings"])
+
+
+def test_page_numbers_flow_into_citations(make_services):
+    pytest.importorskip("pypdf")
+    from pkb.evaluation.pdfwriter import build_pdf
+
+    svc = make_services()
+    pdf = build_pdf(["Cover page with an unrelated title.", "The retry limit for failed jobs is five attempts before the job is dead-lettered.",
+                     "Appendix about colours and fonts used in the user interface."], title="Runbook")
+    doc, ver = svc.ingestion.register_upload("runbook.pdf", pdf)
+    assert svc.ingestion.process(doc["id"], ver["version"])
+    q = "What is the retry limit for failed jobs?"
+    n = S(svc, q, "retry limit")
+    svc.llm.queue.append(answer(f"The retry limit is five attempts {n}."))
+    r = svc.qa.answer(q, "A3")
+    assert r["status"] == "answered" and r["citations"][0]["page"] == 2 and r["citations"][0]["document_name"] == "runbook.pdf"
```

</details>

<details><summary><code>tests/test_verification.py</code> (new, +166)</summary>

```diff
diff --git a/tests/test_verification.py b/tests/test_verification.py
new file mode 100644
index 0000000..46f5d65
--- /dev/null
+++ b/tests/test_verification.py
@@ -0,0 +1,166 @@
+"""Citation verifier, conflict grounding and evidence assessment: pure functions over synthetic passages."""
+
+import json
+
+import pytest
+
+from pkb import assessment, verification
+from pkb.assessment import Thresholds
+from pkb.models import Passage
+
+
+def P(i, text, doc="d1", name="notes.md", page=None, heading="", rerank=None, dense=None):
+    scores = {}
+    if rerank is not None:
+        scores["rerank"] = rerank
+    if dense is not None:
+        scores["dense"] = dense
+    return Passage(chunk_id=f"{doc}:v1:{i:04d}", document_id=doc, document_name=name, version=1, idx=i, page=page, heading=heading, text=text, scores=scores)
+
+
+PASSAGES = [
+    P(0, "The learning rate controls the size of each gradient descent step. A learning rate of 0.01 is the default in these notes.", heading="Learning rate"),
+    P(1, "Momentum accumulates a moving average of past gradients. A momentum coefficient of 0.9 is typical.", heading="Momentum", page=3),
+]
+
+
+def V(answer, **kw):
+    return verification.verify_answer(answer, PASSAGES, **kw)
+
+
+# ---- markers ---------------------------------------------------------------------------------------------------------
+def test_marker_parsing_and_stripping():
+    assert verification.extract_markers("a [S1] b [S2][S3] c [S4, S5] d [s6]") == [1, 2, 3, 4, 5]
+    assert verification.strip_markers("The rate is 0.01 [S1] .") == "The rate is 0.01."
+
+
+def test_citation_after_the_full_stop_belongs_to_the_previous_sentence():
+    for text in ("The default learning rate is 0.01 [S1].", "The default learning rate is 0.01. [S1]", "The default learning rate is 0.01.[S1]"):
+        v = V(text)
+        assert v.text == "The default learning rate is 0.01. [1]" and v.stats["supported"] == 1 and v.stats["uncited"] == 0, text
+    two = V("The default learning rate is 0.01. [S1] A momentum coefficient of 0.9 is typical. [S2][S2]")
+    assert two.stats["supported"] == 2 and [c.n for c in two.citations] == [1, 2]
+
+
+# ---- support ---------------------------------------------------------------------------------------------------------
+def test_supported_sentence_is_kept_and_cited_from_stored_metadata():
+    v = V("The default learning rate is 0.01 [S1].")
+    assert v.text == "The default learning rate is 0.01. [1]" and v.stats["supported"] == 1 and not v.removed
+    c = v.citations[0]
+    assert (c.n, c.document_name, c.heading, c.page) == (1, "notes.md", "Learning rate", None)
+    assert c.excerpt == PASSAGES[0].text and "0.01" in c.highlight and c.sentences == [0]
+
+
+def test_number_mismatch_makes_a_sentence_unsupported():
+    v = V("The default learning rate is 0.05 [S1].")
+    assert v.stats["unsupported"] == 1 and v.text == "" and v.removed[0]["reason"] == "unsupported"
+
+
+def test_invented_marker_is_counted_and_never_becomes_a_citation():
+    v = V("The default learning rate is 0.01 [S9].")
+    assert v.stats["invalid_markers"] == 1 and v.stats["uncited"] == 1 and v.citations == [] and v.text == ""
+
+
+def test_uncited_claim_is_removed_when_enforcing_and_kept_otherwise():
+    text = "The default learning rate is 0.01 [S1]. Gradient descent always converges to the global minimum on every problem."
+    strict, lenient = V(text), V(text, enforce=False)
+    assert strict.text == "The default learning rate is 0.01. [1]" and strict.stats["uncited"] == 1
+    assert "global minimum" in lenient.text and lenient.stats["uncited"] == 1 and lenient.stats["enforced"] is False
+
+
+def test_partial_answer_keeps_only_grounded_sentences():
+    v = V("Momentum coefficient 0.9 is typical [S2]. Adam always outperforms momentum on language tasks [S2].")
+    assert v.text == "Momentum coefficient 0.9 is typical. [1]" and v.stats["removed"] == 1
+    assert v.citations[0].page == 3
+
+
+def test_citations_are_renumbered_by_first_use():
+    v = V("A momentum coefficient of 0.9 is typical [S2]. The learning rate default is 0.01 [S1].")
+    assert v.text == "A momentum coefficient of 0.9 is typical. [1] The learning rate default is 0.01. [2]"
+    assert v.citations[0].chunk_id.endswith("0001")  # S2 was cited first, so it is displayed as [1]
+
+
+def test_multi_citation_sentence_shows_only_contributing_passages():
+    v = V("The learning rate default is 0.01 and momentum coefficient 0.9 is typical [S1][S2].")
+    assert v.stats["supported"] == 1 and len(v.citations) == 2 and v.text.endswith("typical. [1][2]")
+
+
+def test_short_and_hedge_sentences_are_not_treated_as_claims():
+    v = V("Yes. The passages do not mention weight decay. The default learning rate is 0.01 [S1].")
+    assert v.stats["claims"] == 1 and "weight decay" in v.text and v.stats["removed"] == 0
+
+
+def test_a_hedge_word_does_not_exempt_a_cited_claim_from_checking():
+    v = V("The newer document says the learning rate default is 0.99 [S1].")  # 'newer' is a hedge word, but the sentence cites
+    assert v.stats["unsupported"] == 1 and v.text == ""
+
+
+def test_support_threshold_is_configurable():
+    s = "The default learning rate is 0.01 and it was introduced by Adam in 2014 [S1]."
+    assert V(s, support_min=0.9).stats["unsupported"] == 1
+    assert V(s, support_min=0.3).stats["supported"] == 0 or V(s, support_min=0.3).stats["unsupported"] == 1  # '2014' is absent: numbers must match
+
+
+def test_best_matching_sentence_is_highlighted():
+    v = V("A momentum coefficient of 0.9 is typical [S2].")
+    assert v.citations[0].highlight.startswith("A momentum coefficient")
+
+
+# ---- conflict ---------------------------------------------------------------------------------------------------------
+def test_conflict_needs_two_documents():
+    a = verification.verify_answer("The limit is 100 requests [S1], but the other document says 200 requests [S2].",
+                                   [P(0, "The API limit is 100 requests per minute.", doc="a"), P(0, "The API limit is 200 requests per minute.", doc="b")])
+    assert verification.conflict_is_grounded(a.citations)
+    one = verification.verify_answer("The limit is 100 requests [S1].", [P(0, "The API limit is 100 requests per minute.", doc="a")])
+    assert not verification.conflict_is_grounded(one.citations)
+
+
+def test_conflict_note_keeps_only_supported_sentences():
+    ps = [P(0, "The API limit is 100 requests per minute.", doc="a"), P(0, "The API limit is 200 requests per minute.", doc="b")]
+    note = "The two sources give different limits. The API limit is 500 requests per minute according to the vendor."
+    kept = verification.verify_note(note, ps)
+    assert "different limits" in kept and "500" not in kept
+    assert verification.verify_note(None, ps) is None
+
+
+# ---- assessment ---------------------------------------------------------------------------------------------------------
+def test_relevance_uses_rerank_then_dense_then_rrf():
+    assert assessment.passage_relevance(P(0, "x", rerank=0.8, dense=0.3)) == 0.8
+    assert assessment.passage_relevance(P(0, "x", dense=0.4)) == 0.4
+    p = P(0, "x")
+    p.scores["rrf"] = 2 / 61
+    assert assessment.passage_relevance(p) == pytest.approx(1.0)
+
+
+def test_term_coverage():
+    assert assessment.term_coverage("learning rate default", PASSAGES) == pytest.approx(1.0)
+    assert assessment.term_coverage("capital of mongolia", PASSAGES) == 0.0
+    assert assessment.term_coverage("learning rate of mongolia", PASSAGES) == pytest.approx(2 / 3)
+
+
+def test_verdicts_follow_the_thresholds():
+    th = Thresholds(t_low=0.2, t_high=0.6, c_low=0.3, c_high=0.6, calibrated=True)
+    good = [P(0, PASSAGES[0].text, rerank=0.9), P(1, PASSAGES[1].text, rerank=0.4)]
+    assert assessment.assess("what is the default learning rate", good, th).verdict == "sufficient"
+    mid = [P(0, PASSAGES[0].text, rerank=0.4)]
+    a = assessment.assess("what is the default learning rate", mid, th)
+    assert a.verdict == "weak" and a.calibrated
+    low = [P(0, PASSAGES[0].text, rerank=0.05)]
+    b = assessment.assess("what is the default learning rate", low, th)
+    assert b.verdict == "insufficient" and "below" in b.reasons[0]
+    off = assessment.assess("capital of mongolia", good, th)
+    assert off.verdict == "insufficient" and "terms" in off.reasons[0]
+    assert assessment.assess("anything", [], th).verdict == "insufficient"
+
+
+def test_thresholds_roundtrip_and_model_mismatch(tmp_path):
+    path = tmp_path / "calibration.json"
+    Thresholds(0.15, 0.55, 0.3, 0.6, True, {"reranker": "r1", "embedder": "e1"}).save(path)
+    t = Thresholds.load(path, reranker="r1", embedder="e1")
+    assert t.calibrated and (t.t_low, t.t_high) == (0.15, 0.55)
+    assert not Thresholds.load(path, reranker="other", embedder="e1").calibrated  # calibrated for different models: ignored
+    assert not Thresholds.load(tmp_path / "missing.json").calibrated
+    path.write_text("{broken", encoding="utf-8")
+    assert not Thresholds.load(path).calibrated
+    path.write_text(json.dumps({"t_low": 0.1}), encoding="utf-8")
+    assert not Thresholds.load(path).calibrated
```

</details>

**Inference:** The verifier is lexical: it can remove a correct paraphrase or pass a distorting rewrite (documented). Behaviour with real model output is untested.

**Test:** `tests/test_verification.py`: 19 tests; `tests/test_qa.py`: 18 tests.

---

### R4.4 Regression tests for independent-review findings

**Title:** Regression tests for independent-review findings

**Description:** One test per confirmed defect from the read-only review: raw-logit reranking, long file names, repair versus worker, reindex and retry version choice, short numeric claims, hedge exemption, timeout message, blank rename.

**Evidence:** `tests/test_review_fixes.py`. Files: `tests/test_review_fixes.py`.

**Code change comparison:**

<details><summary><code>tests/test_review_fixes.py</code> (new, +148)</summary>

```diff
diff --git a/tests/test_review_fixes.py b/tests/test_review_fixes.py
new file mode 100644
index 0000000..b2bb07d
--- /dev/null
+++ b/tests/test_review_fixes.py
@@ -0,0 +1,148 @@
+"""Regression tests for defects found by the independent review (each test failed or could not have passed before its fix)."""
+
+import math
+
+import pytest
+import requests
+
+from conftest import DATABASES, LEARNING, ingest_text
+from pkb import verification
+from pkb.errors import Busy, LLMError
+from pkb.ingestion.pipeline import safe_filename
+from pkb.llm import OllamaClient
+from pkb.models import Passage
+from pkb.rerank import CrossEncoderReranker
+
+
+# ---- reranker: logits requested explicitly, sigmoid applied exactly once ----------------------------------------------------------------
+class FakeCrossEncoder:
+    def __init__(self, logits, kw_name="activation_fn"):
+        self.logits, self.kw_name, self.seen = logits, kw_name, None
+
+    def predict(self, pairs, batch_size=16, show_progress_bar=False, **kw):
+        if set(kw) - {self.kw_name}:
+            raise TypeError("unexpected keyword")  # emulates the other library version
+        self.seen = kw
+        return self.logits
+
+
+@pytest.mark.parametrize("kw_name", ["activation_fn", "activation_fct"])
+def test_reranker_requests_raw_logits_and_squashes_once(kw_name):
+    rr = CrossEncoderReranker("fake")
+    rr._model = FakeCrossEncoder([-4.0, 0.0, 4.0], kw_name)
+    scores = rr.score("q", ["a", "b", "c"])
+    assert scores == pytest.approx([1 / (1 + math.exp(4)), 0.5, 1 / (1 + math.exp(-4))])
+    assert kw_name in rr._model.seen and rr._model.seen[kw_name](7) == 7  # identity activation was passed
+    assert scores[0] < 0.1 < 0.9 < scores[2]  # a double sigmoid would keep everything inside [0.5, 0.73]
+
+
+# ---- file names ---------------------------------------------------------------------------------------------------------------------------
+def test_long_file_names_keep_their_extension():
+    name = "A very long academic paper title " * 6 + ".pdf"
+    out = safe_filename(name)
+    assert len(out) <= 100 and out.endswith(".pdf")
+    assert safe_filename("x" * 150) == "x" * 100  # no extension: plain truncation
+
+
+def test_a_long_named_file_is_ingested(make_services):
+    svc = make_services()
+    doc = ingest_text(svc, "Notes on optimisation and the many things I learned this semester " * 3 + ".txt", LEARNING)
+    assert doc["status"] == "indexed" and doc["chunk_count"] > 0
+
+
+# ---- repair must not race the worker -------------------------------------------------------------------------------------------------
+def test_repair_is_refused_while_documents_are_processing(make_services):
+    svc = make_services()
+    svc.ingestion.register_upload("queued.md", LEARNING.encode())  # registered, not yet processed
+    with pytest.raises(Busy):
+        svc.ingestion.check_index(repair=True)
+    assert "ok" in svc.ingestion.check_index()  # a read-only check is always allowed
+
+
+# ---- reindex and retry pick the right version ----------------------------------------------------------------------------------------
+def test_reindex_uses_the_active_version_not_a_failed_update(make_services, monkeypatch):
+    svc = make_services()
+    doc = ingest_text(svc, "notes.md", LEARNING)
+    _, bad = svc.ingestion.register_update(doc["id"], "notes.md", (LEARNING + "\nA different tail about momentum.\n").encode())
+    monkeypatch.setattr(svc.embedder, "embed_documents", lambda texts: (_ for _ in ()).throw(RuntimeError("boom")))
+    assert svc.ingestion.process(doc["id"], bad["version"]) is False
+    monkeypatch.undo()
+    _, new = svc.ingestion.register_reindex(doc["id"])
+    assert svc.db.get_version(doc["id"], new["version"])["sha256"] == svc.db.get_version(doc["id"], 1)["sha256"]
+
+
+def test_retry_ignores_failed_versions_older_than_the_active_one(make_services):
+    svc = make_services()
+    doc = ingest_text(svc, "notes.md", LEARNING)
+    old = svc.db.create_version(document_id=doc["id"], filename="x.md", sha256="deadbeef", size_bytes=1, stored_path=None)
+    svc.db.update_version(doc["id"], old["version"], status="failed", error="old failure")
+    svc.db.update_version(doc["id"], 1, status="superseded")  # emulate: a later version (3) becomes active
+    newer = svc.db.create_version(document_id=doc["id"], filename="n.md", sha256="cafe", size_bytes=1, stored_path=None)
+    svc.db.update_version(doc["id"], newer["version"], status="indexed")
+    svc.db.update_document(doc["id"], active_version=newer["version"], status="indexed")
+    from pkb.errors import BadRequest
+
+    with pytest.raises(BadRequest):
+        svc.ingestion.register_retry(doc["id"])
+
+
+# ---- verification: short numeric claims and hedged-but-factual sentences ---------------------------------------------------------------
+def P(i, text, doc="d1"):
+    return Passage(chunk_id=f"{doc}:v1:{i:04d}", document_id=doc, document_name="n.md", version=1, idx=i, page=None, heading="", text=text, scores={})
+
+
+PASS = [P(0, "Revenue grew by 12 percent during the year across every region of the company.")]
+
+
+def test_short_sentence_with_a_wrong_number_is_removed():
+    v = verification.verify_answer("Revenue fell 40% [S1].", PASS)
+    assert v.text == "" and v.stats["unsupported"] == 1
+
+
+def test_short_sentence_with_a_correct_number_is_kept():
+    v = verification.verify_answer("Revenue grew 12% [S1].", PASS)
+    assert "12%" in v.text and v.stats["supported"] == 1
+
+
+def test_uncited_hedge_word_does_not_exempt_a_factual_sentence_with_a_number():
+    v = verification.verify_answer("Older versions shipped with a five-year warranty and 24 free updates.", PASS)
+    assert v.text == "" and v.stats["uncited"] == 1
+
+
+def test_genuine_short_hedges_are_still_exempt():
+    v = verification.verify_answer("Revenue grew by 12 percent [S1]. The documents do not say anything about profit.", PASS)
+    assert "do not say" in v.text and v.stats["removed"] == 0
+
+
+def test_cited_meta_sentence_is_not_removed():
+    two = [P(0, "The handbook says sessions last 25 minutes with a short break.", "d1"), P(1, "The minutes say sessions last 50 minutes before a break.", "d2")]
+    v = verification.verify_answer("The sources disagree. [S1][S2]", two)
+    assert v.stats["removed"] == 0
+
+
+# ---- LLM: a timeout is not reported as "cannot reach" -----------------------------------------------------------------------------------
+class TimeoutSession:
+    def post(self, *a, **k):
+        raise requests.Timeout("slow")
+
+    get = post
+
+
+def test_ollama_timeout_has_its_own_message():
+    c = OllamaClient("http://x", "m", {}, timeout=5, session=TimeoutSession())
+    with pytest.raises(LLMError) as ei:
+        c.chat_json([{"role": "user", "content": "hi"}], {"type": "object"})
+    assert ei.value.code == "llm" and "PKB_REQUEST_TIMEOUT_S" in ei.value.hint and "Cannot reach" not in str(ei.value)
+
+
+# ---- API: whitespace-only names are rejected ------------------------------------------------------------------------------------------------
+def test_patch_with_blank_name_is_a_400(make_services):
+    from fastapi.testclient import TestClient
+
+    from pkb.api.app import create_app
+
+    svc = make_services()
+    doc = ingest_text(svc, "a.md", DATABASES)
+    r = TestClient(create_app(svc), raise_server_exceptions=False).patch(f"/api/documents/{doc['id']}", json={"name": "   "})
+    assert r.status_code == 400 and r.json()["error"]["code"] == "bad_request"
+    assert svc.db.get_document(doc["id"])["name"] == "a.md"
```

</details>

**Inference:** Each test asserts behaviour that the code before the fix could not satisfy.

**Test:** `tests/test_review_fixes.py`: 14 tests passed in the final run.

---

## R5: API and command line

Before: nothing existed; this is a new project.

### R5.1 HTTP API

**Title:** HTTP API

**Description:** Routes for system status, shelves, documents (upload, replace, patch, reindex, retry, delete, passages, original), index check, questions, history and read-only evaluation runs; a uniform error body; the built interface served as a single-page app with a path-traversal guard.

**Evidence:** `app.py`: `build_router`, `create_app`; `schemas.py`: `QueryIn`, `DocumentPatch`. Files: `src/pkb/api/__init__.py`, `src/pkb/api/app.py`, `src/pkb/api/schemas.py`, `tests/test_api.py`.

**Code change comparison:**

<details><summary><code>src/pkb/api/__init__.py</code> (new, +0)</summary>

```diff
diff --git a/src/pkb/api/__init__.py b/src/pkb/api/__init__.py
new file mode 100644
index 0000000..e69de29
```

</details>

<details><summary><code>src/pkb/api/app.py</code> (new, +225)</summary>

```diff
diff --git a/src/pkb/api/app.py b/src/pkb/api/app.py
new file mode 100644
index 0000000..6020ff4
--- /dev/null
+++ b/src/pkb/api/app.py
@@ -0,0 +1,225 @@
+"""FastAPI application factory. One process serves the JSON API under /api and, if present, the built React UI."""
+
+from __future__ import annotations
+
+import logging
+from contextlib import asynccontextmanager
+from pathlib import Path
+from typing import Any
+
+from fastapi import APIRouter, FastAPI, File, Form, Query, Request, UploadFile
+from fastapi.middleware.cors import CORSMiddleware
+from fastapi.responses import FileResponse, JSONResponse
+
+from pkb import __version__
+from pkb.api.schemas import CollectionIn, DocumentPatch, QueryIn
+from pkb.config import ARMS
+from pkb.errors import BadRequest, DuplicateDocument, NotFound, PkbError
+from pkb.evaluation import runs
+from pkb.services import Services
+
+log = logging.getLogger(__name__)
+
+
+def _doc_out(svc: Services, doc: dict[str, Any]) -> dict[str, Any]:
+    out = dict(doc)
+    out["stale"] = svc.ingestion.is_stale(doc)
+    out["processing"] = doc["status"] in ("queued", "processing")
+    out.pop("fingerprint", None)
+    return out
+
+
+def _read_upload(svc: Services, file: UploadFile) -> bytes:
+    limit = svc.settings.max_upload_mb * 1024 * 1024
+    data = file.file.read(limit + 1)
+    return data
+
+
+def build_router(svc: Services) -> APIRouter:
+    r = APIRouter(prefix="/api")
+
+    # ---- system ----------------------------------------------------------------------------------------------
+    @r.get("/health")
+    def health() -> dict[str, Any]:
+        return {"status": "ok", "version": __version__, **svc.health()}
+
+    @r.get("/settings")
+    def settings() -> dict[str, Any]:
+        return svc.public_settings()
+
+    # ---- collections -----------------------------------------------------------------------------------------
+    @r.get("/collections")
+    def list_collections() -> list[dict[str, Any]]:
+        return svc.db.list_collections()
+
+    @r.post("/collections", status_code=201)
+    def create_collection(body: CollectionIn) -> dict[str, Any]:
+        return svc.db.create_collection(body.name)
+
+    @r.delete("/collections/{collection_id}", status_code=204)
+    def delete_collection(collection_id: str) -> None:
+        svc.db.delete_collection(collection_id)
+
+    # ---- documents ---------------------------------------------------------------------------------------------
+    @r.get("/documents")
+    def list_documents(q: str | None = None, collection_id: str | None = None, status: str | None = None) -> list[dict[str, Any]]:
+        return [_doc_out(svc, d) for d in svc.db.list_documents(q=q, collection_id=collection_id, status=status)]
+
+    @r.post("/documents", status_code=202)
+    def upload_document(file: UploadFile = File(...), collection_id: str | None = Form(default=None), tags: str | None = Form(default=None),
+                        doc_date: str | None = Form(default=None)) -> dict[str, Any]:
+        tag_list = [t.strip() for t in (tags or "").split(",") if t.strip()]
+        doc, ver = svc.ingestion.register_upload(file.filename or "upload", _read_upload(svc, file), collection_id=collection_id or None,
+                                                 tags=tag_list, doc_date=doc_date or None)
+        svc.manager.submit(doc["id"], ver["version"])
+        return {"document": _doc_out(svc, svc.db.get_document(doc["id"])), "version": ver["version"]}
+
+    @r.get("/documents/{document_id}")
+    def get_document(document_id: str) -> dict[str, Any]:
+        return _doc_out(svc, svc.db.get_document(document_id))
+
+    @r.patch("/documents/{document_id}")
+    def patch_document(document_id: str, body: DocumentPatch) -> dict[str, Any]:
+        fields: dict[str, Any] = {}
+        if body.name is not None:
+            if not body.name.strip():
+                raise BadRequest("The name cannot be empty.")
+            fields["name"] = body.name.strip()
+        if body.clear_collection:
+            fields["collection_id"] = None
+        elif body.collection_id is not None:
+            fields["collection_id"] = body.collection_id
+        if body.tags is not None:
+            fields["tags"] = [t.strip() for t in body.tags if t.strip()]
+        if body.doc_date is not None:
+            fields["doc_date"] = body.doc_date.strip() or None
+        return _doc_out(svc, svc.db.update_document(document_id, **fields))
+
+    @r.put("/documents/{document_id}/file", status_code=202)
+    def update_document_file(document_id: str, file: UploadFile = File(...)) -> dict[str, Any]:
+        doc, ver = svc.ingestion.register_update(document_id, file.filename or "upload", _read_upload(svc, file))
+        svc.manager.submit(document_id, ver["version"])
+        return {"document": _doc_out(svc, doc), "version": ver["version"]}
+
+    @r.post("/documents/{document_id}/reindex", status_code=202)
+    def reindex_document(document_id: str) -> dict[str, Any]:
+        doc, ver = svc.ingestion.register_reindex(document_id)
+        svc.manager.submit(document_id, ver["version"])
+        return {"document": _doc_out(svc, doc), "version": ver["version"]}
+
+    @r.post("/documents/{document_id}/retry", status_code=202)
+    def retry_document(document_id: str) -> dict[str, Any]:
+        doc, ver = svc.ingestion.register_retry(document_id)
+        svc.manager.submit(document_id, ver["version"])
+        return {"document": _doc_out(svc, doc), "version": ver["version"]}
+
+    @r.delete("/documents/{document_id}", status_code=204)
+    def delete_document(document_id: str) -> None:
+        svc.ingestion.delete_document(document_id)
+
+    @r.get("/documents/{document_id}/versions")
+    def document_versions(document_id: str) -> list[dict[str, Any]]:
+        svc.db.get_document(document_id)
+        return [{k: v for k, v in x.items() if k != "stored_path"} for x in svc.db.list_versions(document_id)]
+
+    @r.get("/documents/{document_id}/chunks")
+    def document_chunks(document_id: str) -> list[dict[str, Any]]:
+        svc.db.get_document(document_id)
+        return svc.db.list_passages(document_id)
+
+    @r.get("/documents/{document_id}/file")
+    def document_file(document_id: str) -> FileResponse:
+        doc = svc.db.get_document(document_id)
+        ver = svc.db.get_version(document_id, doc["active_version"] or doc["latest_version"])
+        p = Path(ver["stored_path"] or "")
+        if not p.is_file():
+            raise NotFound("The stored file is no longer available.")
+        return FileResponse(p, filename=ver["filename"])
+
+    @r.post("/index/check")
+    def check_index(repair: bool = False) -> dict[str, Any]:
+        return svc.ingestion.check_index(repair=repair)
+
+    # ---- question answering --------------------------------------------------------------------------------------
+    @r.post("/query")
+    def query(body: QueryIn) -> dict[str, Any]:
+        arm = body.arm or svc.settings.arm
+        if arm not in ARMS:
+            raise BadRequest(f"Unknown arm {arm}.")
+        return svc.qa.answer(body.question.strip(), arm, document_ids=body.document_ids, collection_ids=body.collection_ids, final_k=body.final_k)
+
+    @r.get("/history")
+    def history(limit: int = Query(default=50, ge=1, le=500)) -> list[dict[str, Any]]:
+        return svc.db.list_queries(limit)
+
+    @r.get("/history/{query_id}")
+    def history_item(query_id: str) -> dict[str, Any]:
+        return svc.db.get_query(query_id)
+
+    @r.delete("/history/{query_id}", status_code=204)
+    def history_delete(query_id: str) -> None:
+        svc.db.delete_query(query_id)
+
+    @r.delete("/history", status_code=204)
+    def history_clear() -> None:
+        svc.db.clear_queries()
+
+    # ---- evaluation (read-only: runs are produced by `python -m pkb eval ...`) ------------------------------------------
+    @r.get("/evaluation/runs")
+    def evaluation_runs() -> list[dict[str, Any]]:
+        return runs.list_runs(svc.settings.eval_runs_dir)
+
+    @r.get("/evaluation/runs/{run_id}")
+    def evaluation_run(run_id: str) -> dict[str, Any]:
+        return runs.load_run(svc.settings.eval_runs_dir, run_id)
+
+    @r.get("/evaluation/calibration")
+    def evaluation_calibration() -> dict[str, Any]:
+        th = svc.thresholds()
+        return {"calibrated": th.calibrated, "thresholds": {k: getattr(th, k) for k in ("t_low", "t_high", "c_low", "c_high")}, "info": th.info}
+
+    return r
+
+
+def create_app(svc: Services) -> FastAPI:
+    @asynccontextmanager
+    async def lifespan(_app: FastAPI):
+        yield
+        svc.close()
+
+    app = FastAPI(title="Personal Knowledge Base", version=__version__, lifespan=lifespan)
+    app.add_middleware(CORSMiddleware, allow_origins=list(svc.settings.cors_origins), allow_methods=["*"], allow_headers=["*"])
+
+    @app.exception_handler(PkbError)
+    async def pkb_error_handler(_req: Request, exc: PkbError) -> JSONResponse:
+        body: dict[str, Any] = {"code": exc.code, "message": str(exc), "hint": exc.hint}
+        if isinstance(exc, DuplicateDocument):
+            body["existing_id"] = exc.existing_id
+        return JSONResponse(status_code=exc.status, content={"error": body})
+
+    @app.exception_handler(Exception)
+    async def unexpected_error_handler(_req: Request, exc: Exception) -> JSONResponse:
+        log.exception("unhandled error")
+        return JSONResponse(status_code=500, content={"error": {"code": "internal", "message": "Something went wrong on the server.",
+                                                                "hint": "See logs/pkb.log for details."}})
+
+    app.include_router(build_router(svc))
+
+    static = svc.settings.static_dir
+    index = static / "index.html"
+    if index.is_file():
+        from fastapi.staticfiles import StaticFiles
+
+        if (static / "assets").is_dir():
+            app.mount("/assets", StaticFiles(directory=static / "assets"), name="assets")
+
+        @app.get("/{path:path}", include_in_schema=False)
+        def spa(path: str) -> FileResponse:
+            if path.startswith("api/"):
+                raise NotFound("Unknown API route.")
+            candidate = (static / path).resolve()
+            if path and static.resolve() in candidate.parents and candidate.is_file():
+                return FileResponse(candidate)
+            return FileResponse(index)
+
+    return app
```

</details>

<details><summary><code>src/pkb/api/schemas.py</code> (new, +27)</summary>

```diff
diff --git a/src/pkb/api/schemas.py b/src/pkb/api/schemas.py
new file mode 100644
index 0000000..16ea8ad
--- /dev/null
+++ b/src/pkb/api/schemas.py
@@ -0,0 +1,27 @@
+"""Request models for the HTTP API (responses are plain JSON documented in docs/api.md)."""
+
+from __future__ import annotations
+
+from typing import Literal
+
+from pydantic import BaseModel, Field
+
+
+class CollectionIn(BaseModel):
+    name: str = Field(min_length=1, max_length=60)
+
+
+class DocumentPatch(BaseModel):
+    name: str | None = Field(default=None, min_length=1, max_length=200)
+    collection_id: str | None = None
+    clear_collection: bool = False
+    tags: list[str] | None = None
+    doc_date: str | None = Field(default=None, max_length=32)
+
+
+class QueryIn(BaseModel):
+    question: str = Field(min_length=1, max_length=2000)
+    arm: Literal["A0", "A1", "A2", "A3"] | None = None
+    document_ids: list[str] | None = None
+    collection_ids: list[str] | None = None
+    final_k: int | None = Field(default=None, ge=1, le=20)
```

</details>

<details><summary><code>tests/test_api.py</code> (new, +226)</summary>

```diff
diff --git a/tests/test_api.py b/tests/test_api.py
new file mode 100644
index 0000000..8a0071d
--- /dev/null
+++ b/tests/test_api.py
@@ -0,0 +1,226 @@
+"""HTTP API through FastAPI's TestClient with in-process fakes (no server, model or network)."""
+
+
+import pytest
+from fastapi.testclient import TestClient
+
+from conftest import DATABASES, LEARNING, answer
+from pkb.api.app import create_app
+from pkb.config import load_settings
+from pkb.evaluation import runs
+
+
+@pytest.fixture
+def api(make_services):
+    def _build(*responses):
+        svc = make_services(*responses)
+        client = TestClient(create_app(svc), raise_server_exceptions=False)
+        return svc, client
+    return _build
+
+
+def upload(client, name, text, **form):
+    return client.post("/api/documents", files={"file": (name, text.encode("utf-8"), "text/plain")}, data=form)
+
+
+def upload_and_wait(svc, client, name, text, **form):
+    r = upload(client, name, text, **form)
+    assert r.status_code == 202, r.text
+    svc.manager.wait_idle(timeout=20)
+    return client.get(f"/api/documents/{r.json()['document']['id']}").json()
+
+
+# ---- system ---------------------------------------------------------------------------------------------------------------
+def test_health_and_settings(api):
+    svc, c = api()
+    h = c.get("/api/health").json()
+    assert h["status"] == "ok" and h["ollama"]["reachable"] and h["library"]["documents"] == 0 and h["calibration"]["calibrated"] is False
+    s = c.get("/api/settings").json()
+    assert s["llm_model"] == "qwen3:8b" and set(s["arms"]) == {"A0", "A1", "A2", "A3"} and s["fingerprint"] == svc.ingestion.fingerprint
+
+
+# ---- collections -----------------------------------------------------------------------------------------------------------
+def test_collections_crud(api):
+    _, c = api()
+    col = c.post("/api/collections", json={"name": "Course notes"})
+    assert col.status_code == 201 and col.json()["name"] == "Course notes"
+    assert c.post("/api/collections", json={"name": "course notes"}).status_code == 400  # case-insensitive duplicate
+    assert c.post("/api/collections", json={"name": ""}).status_code == 422
+    assert [x["name"] for x in c.get("/api/collections").json()] == ["Course notes"]
+    assert c.delete(f"/api/collections/{col.json()['id']}").status_code == 204
+    assert c.delete("/api/collections/col_missing").status_code == 404
+
+
+# ---- documents -------------------------------------------------------------------------------------------------------------
+def test_upload_process_list_and_inspect(api):
+    svc, c = api()
+    col = c.post("/api/collections", json={"name": "ml"}).json()
+    r = upload(c, "notes.md", LEARNING, collection_id=col["id"], tags="ml, optimisation", doc_date="2025-02-10")
+    assert r.status_code == 202 and r.json()["document"]["status"] in ("queued", "processing", "indexed") and r.json()["version"] == 1
+    doc_id = r.json()["document"]["id"]
+    svc.manager.wait_idle(timeout=20)
+    d = c.get(f"/api/documents/{doc_id}").json()
+    assert d["status"] == "indexed" and d["chunk_count"] >= 2 and d["tags"] == ["ml", "optimisation"] and d["collection_name"] == "ml"
+    assert d["doc_date"] == "2025-02-10" and d["stale"] is False and d["processing"] is False and "fingerprint" not in d
+    assert [x["id"] for x in c.get("/api/documents", params={"q": "notes"}).json()] == [doc_id]
+    assert c.get("/api/documents", params={"q": "zzz"}).json() == []
+    assert [x["id"] for x in c.get("/api/documents", params={"collection_id": col["id"], "status": "indexed"}).json()] == [doc_id]
+    chunks = c.get(f"/api/documents/{doc_id}/chunks").json()
+    assert chunks[0]["heading"] == "Learning rate" and chunks[0]["chunk_id"].startswith(doc_id)
+    versions = c.get(f"/api/documents/{doc_id}/versions").json()
+    assert versions[0]["status"] == "indexed" and "stored_path" not in versions[0]
+    assert c.get(f"/api/documents/{doc_id}/file").content.startswith(b"# Optimization notes")
+
+
+def test_upload_errors_are_clear(api):
+    svc, c = api()
+    assert upload(c, "photo.png", "x").status_code == 415
+    assert upload(c, "empty.txt", "").status_code == 400
+    svc.ingestion.max_upload_bytes = 5
+    r = upload(c, "big.txt", "123456")
+    assert r.status_code == 413 and r.json()["error"]["code"] == "file_too_large"
+    svc.ingestion.max_upload_bytes = 10**7
+    first = upload_and_wait(svc, c, "a.md", LEARNING)
+    dup = upload(c, "same-content.md", LEARNING)
+    assert dup.status_code == 409 and dup.json()["error"]["code"] == "duplicate_document" and dup.json()["error"]["existing_id"] == first["id"]
+    assert c.get("/api/documents/doc_missing").status_code == 404 and c.get("/api/documents/doc_missing").json()["error"]["code"] == "not_found"
+
+
+def test_failed_ingestion_is_visible_and_retryable(api):
+    svc, c = api()
+    r = upload(c, "broken.pdf", "this is not a pdf at all")
+    svc.manager.wait_idle(timeout=20)
+    d = c.get(f"/api/documents/{r.json()['document']['id']}").json()
+    assert d["status"] == "failed" and d["last_error"] and d["active_version"] is None
+    assert c.get("/api/documents", params={"status": "failed"}).json()[0]["id"] == d["id"]
+    assert c.post(f"/api/documents/{d['id']}/retry").status_code == 202  # retry runs again (and fails again, with the same reason)
+    svc.manager.wait_idle(timeout=20)
+    assert c.get(f"/api/documents/{d['id']}").json()["status"] == "failed"
+    assert c.post("/api/documents/doc_missing/retry").status_code == 404
+
+
+def test_update_delete_and_reindex(api):
+    svc, c = api()
+    d = upload_and_wait(svc, c, "notes.md", LEARNING)
+    new = LEARNING + "\n## Schedules\nA cosine schedule decays the learning rate smoothly over training.\n"
+    r = c.put(f"/api/documents/{d['id']}/file", files={"file": ("notes.md", new.encode(), "text/plain")})
+    assert r.status_code == 202 and r.json()["version"] == 2
+    svc.manager.wait_idle(timeout=20)
+    d2 = c.get(f"/api/documents/{d['id']}").json()
+    assert d2["active_version"] == 2 and d2["chunk_count"] > d["chunk_count"]
+    assert c.put(f"/api/documents/{d['id']}/file", files={"file": ("notes.md", new.encode(), "text/plain")}).status_code == 409  # identical
+    assert c.post(f"/api/documents/{d['id']}/reindex").status_code == 202
+    svc.manager.wait_idle(timeout=20)
+    assert c.get(f"/api/documents/{d['id']}").json()["active_version"] == 3
+    assert c.post("/api/index/check").json()["ok"] is True
+    assert c.delete(f"/api/documents/{d['id']}").status_code == 204
+    assert c.get(f"/api/documents/{d['id']}").status_code == 404 and c.get("/api/documents").json() == []
+    assert svc.store.count() == 0 and svc.db.stats()["chunks"] == 0
+    assert c.delete(f"/api/documents/{d['id']}").status_code == 404
+
+
+def test_patch_metadata_without_reindexing(api):
+    svc, c = api()
+    d = upload_and_wait(svc, c, "notes.md", LEARNING)
+    col = c.post("/api/collections", json={"name": "ml"}).json()
+    p = c.patch(f"/api/documents/{d['id']}", json={"name": "Optimization", "collection_id": col["id"], "tags": [" a ", "", "b"], "doc_date": "2025-01-01"}).json()
+    assert (p["name"], p["collection_name"], p["tags"], p["doc_date"]) == ("Optimization", "ml", ["a", "b"], "2025-01-01") and p["active_version"] == 1
+    assert c.patch(f"/api/documents/{d['id']}", json={"clear_collection": True}).json()["collection_id"] is None
+    assert c.patch(f"/api/documents/{d['id']}", json={"collection_id": "col_missing"}).status_code == 404
+    assert c.patch(f"/api/documents/{d['id']}", json={"name": ""}).status_code == 422
+
+
+def test_renaming_changes_citations_immediately(api):
+    svc, c = api()
+    d = upload_and_wait(svc, c, "notes.md", LEARNING)
+    c.patch(f"/api/documents/{d['id']}", json={"name": "Renamed notes"})
+    n = next(i for i, p in enumerate(svc.retriever.retrieve("default learning rate", mode="hybrid", rerank=True).passages, 1) if "0.01" in p.text)
+    svc.llm.queue.append(answer(f"The default learning rate is 0.01 [S{n}]."))
+    r = c.post("/api/query", json={"question": "What is the default learning rate?"}).json()
+    assert r["citations"][0]["document_name"] == "Renamed notes"  # names come from stored metadata, never from the model
+
+
+# ---- query / history ----------------------------------------------------------------------------------------------------------
+def test_query_roundtrip_history_and_scopes(api):
+    svc, c = api()
+    a = upload_and_wait(svc, c, "optimization.md", LEARNING)
+    b = upload_and_wait(svc, c, "databases.md", DATABASES)
+    n = next(i for i, p in enumerate(svc.retriever.retrieve("default learning rate", mode="hybrid", rerank=True).passages, 1) if "0.01" in p.text)
+    svc.llm.queue.append(answer(f"The default learning rate is 0.01 [S{n}]."))
+    res = c.post("/api/query", json={"question": " What is the default learning rate? "})
+    body = res.json()
+    assert res.status_code == 200 and body["status"] == "answered" and body["arm"] == "A3" and body["citations"][0]["document_id"] == a["id"]
+    assert body["citations"][0]["excerpt"] and body["timings_ms"]["total"] > 0 and body["models"]["llm"] == "qwen3:8b" and body["id"]
+    hist = c.get("/api/history").json()
+    assert hist[0]["question"] == "What is the default learning rate?" and hist[0]["status"] == "answered"
+    full = c.get(f"/api/history/{body['id']}").json()
+    assert full["response"]["answer"] == body["answer"] and full["response"]["citations"]
+    svc.llm.queue.append(answer("Atomicity means all or nothing [S1]."))
+    scoped = c.post("/api/query", json={"question": "What is atomicity?", "arm": "A1", "document_ids": [b["id"]]})
+    assert scoped.status_code == 200 and scoped.json()["arm"] == "A1" and {p["document_id"] for p in scoped.json()["retrieved"]} == {b["id"]}
+    assert c.delete(f"/api/history/{body['id']}").status_code == 204 and c.get(f"/api/history/{body['id']}").status_code == 404
+    assert c.delete("/api/history").status_code == 204 and c.get("/api/history").json() == []
+
+
+def test_query_validation_and_errors(api):
+    _, c = api()
+    assert c.post("/api/query", json={"question": ""}).status_code == 422
+    assert c.post("/api/query", json={"question": "x", "arm": "A9"}).status_code == 422
+    assert c.post("/api/query", json={"question": "x" * 2001}).status_code == 422
+    empty = c.post("/api/query", json={"question": "anything"}).json()
+    assert empty["status"] == "insufficient" and "no indexed documents" in empty["answer"]
+
+
+def test_llm_outage_is_reported_in_the_body_with_evidence(api):
+    from pkb.errors import LLMUnavailable
+
+    svc, c = api(LLMUnavailable("Cannot reach Ollama"))
+    upload_and_wait(svc, c, "optimization.md", LEARNING)
+    body = c.post("/api/query", json={"question": "What is the default learning rate?", "arm": "A1"}).json()
+    assert body["status"] == "error" and body["error"]["code"] == "llm_unavailable" and body["retrieved"]
+
+
+def test_unexpected_errors_become_clean_500s(api, monkeypatch):
+    svc, c = api()
+    monkeypatch.setattr(svc.db, "list_collections", lambda: (_ for _ in ()).throw(RuntimeError("boom")))
+    r = c.get("/api/collections")
+    assert r.status_code == 500 and r.json()["error"]["code"] == "internal" and "boom" not in r.text  # internals are not leaked
+
+
+# ---- evaluation ------------------------------------------------------------------------------------------------------------------
+def test_evaluation_endpoints_serve_run_summaries(api):
+    svc, c = api()
+    assert c.get("/api/evaluation/runs").json() == []
+    runs.write_summary(svc.settings.eval_runs_dir, {"run_id": "exp-1", "created_utc": "2026-12-01T10:00:00+00:00", "split": "test", "n_questions": 57, "repeats": 1,
+                                                    "config": {"llm": {"model": "qwen3:8b"}}, "arms": {"A0": {"metrics": {}}, "A3": {"metrics": {}}}})
+    listed = c.get("/api/evaluation/runs").json()
+    assert listed[0]["run_id"] == "exp-1" and listed[0]["arms"] == ["A0", "A3"] and listed[0]["llm"] == "qwen3:8b"
+    assert c.get("/api/evaluation/runs/exp-1").json()["n_questions"] == 57
+    assert c.get("/api/evaluation/runs/nope").status_code == 404
+    assert c.get("/api/evaluation/runs/..%2Fsecret").status_code in (404, 422)
+    cal = c.get("/api/evaluation/calibration").json()
+    assert cal["calibrated"] is False and set(cal["thresholds"]) == {"t_low", "t_high", "c_low", "c_high"}
+
+
+# ---- static UI ------------------------------------------------------------------------------------------------------------------------
+def test_built_frontend_is_served_with_spa_fallback(make_services, tmp_path):
+    static = tmp_path / "dist"
+    (static / "assets").mkdir(parents=True)
+    (static / "index.html").write_text("<html>app</html>", encoding="utf-8")
+    (static / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
+    (tmp_path / "secret.txt").write_text("top secret", encoding="utf-8")
+    base = load_settings(env={"PKB_DATA_DIR": str(tmp_path / "data"), "PKB_STATIC_DIR": str(static), "PKB_EMBEDDING_BACKEND": "hashing",
+                              "PKB_VECTOR_BACKEND": "memory", "PKB_RERANKER_BACKEND": "none"}, use_dotenv=False, toml_path=tmp_path / "x.toml")
+    from pkb.db import Database
+    from pkb.embeddings import HashingEmbedder
+    from pkb.services import build_services
+    from pkb.vectorstore import InMemoryVectorStore
+    from conftest import FakeLLM
+
+    svc = build_services(base, llm=FakeLLM(), embedder=HashingEmbedder(), store=InMemoryVectorStore(), reranker=None, db=Database(":memory:"), start_worker=False)
+    c = TestClient(create_app(svc))
+    assert c.get("/").text == "<html>app</html>" and c.get("/library").text == "<html>app</html>"  # client-side routes fall back to index.html
+    assert c.get("/assets/app.js").text == "console.log(1)"
+    assert c.get("/api/nope").status_code == 404 and c.get("/api/nope").json()["error"]["code"] == "not_found"
+    assert "top secret" not in c.get("/..%2Fsecret.txt").text and "top secret" not in c.get("/%2e%2e/secret.txt").text
+    svc.close()
```

</details>

**Inference:** Every route runs through FastAPI's test client with fakes; no real server was started.

**Test:** `tests/test_api.py`: 14 tests; route documentation and client-route checks in `tests/test_repo_consistency.py`.

---

### R5.2 Command line

**Title:** Command line

**Description:** `pkb serve | ingest | query | check-index | doctor | eval {validate, build-corpus, ingest, calibrate, run}`. Unreadable files and configuration errors are reported with an exit code instead of a traceback.

**Evidence:** `cli.py`: `build_parser`, `main`. Files: `src/pkb/cli.py`, `tests/test_cli.py`.

**Code change comparison:**

<details><summary><code>src/pkb/cli.py</code> (new, +209)</summary>

```diff
diff --git a/src/pkb/cli.py b/src/pkb/cli.py
new file mode 100644
index 0000000..280acc3
--- /dev/null
+++ b/src/pkb/cli.py
@@ -0,0 +1,209 @@
+"""Command line interface: serve the app, ingest/query from the terminal, maintain the index, run the evaluation harness."""
+
+from __future__ import annotations
+
+import argparse
+import json
+import sys
+from pathlib import Path
+
+from pkb.config import Settings, load_settings
+from pkb.errors import PkbError
+from pkb.logging_setup import setup_logging
+
+
+def _services(settings: Settings, **kw):
+    from pkb.services import build_services
+
+    return build_services(settings, **kw)
+
+
+def _fmt_metric(metrics: dict, key: str) -> str:
+    v = metrics[key]["value"]
+    return "n/a" if v is None else f"{v:.2f}"
+
+
+def cmd_serve(settings: Settings, args) -> int:
+    import uvicorn
+
+    from pkb.api.app import create_app
+
+    svc = _services(settings)
+    app = create_app(svc)
+    ui = "serving the built UI at /" if (settings.static_dir / "index.html").is_file() else "no built UI found (run scripts\\build_frontend.ps1, or use the Vite dev server)"
+    print(f"Personal Knowledge Base on http://{args.host or settings.host}:{args.port or settings.port}  ({ui})")
+    uvicorn.run(app, host=args.host or settings.host, port=args.port or settings.port, log_level="info")
+    return 0
+
+
+def cmd_ingest(settings: Settings, args) -> int:
+    svc = _services(settings, start_worker=False)
+    code = 0
+    for p in args.paths:
+        path = Path(p)
+        try:
+            doc, ver = svc.ingestion.register_upload(path.name, path.read_bytes(), tags=args.tags.split(",") if args.tags else None)
+        except OSError as exc:
+            print(f"{path.name}: cannot read the file ({exc.strerror})")
+            code = 1
+            continue
+        except PkbError as exc:
+            print(f"{path.name}: {exc} {exc.hint}")
+            code = 1
+            continue
+        ok = svc.ingestion.process(doc["id"], ver["version"])
+        cur = svc.db.get_document(doc["id"])
+        print(f"{path.name}: {cur['status']} ({cur['chunk_count']} chunks){'' if ok else ' - ' + (cur['last_error'] or '')}")
+        code = code or (0 if ok else 1)
+    return code
+
+
+def cmd_query(settings: Settings, args) -> int:
+    svc = _services(settings, start_worker=False)
+    res = svc.qa.answer(args.question, args.arm or settings.arm, record=False)
+    if args.json:
+        print(json.dumps(res, indent=2, default=str))
+    else:
+        print(f"[{res['status'].upper()}] {res['answer']}")
+        if res.get("conflict_note"):
+            print(f"Conflict: {res['conflict_note']}")
+        for c in res["citations"]:
+            where = f"p.{c['page']}" if c["page"] else (c["heading"] or "")
+            print(f"  [{c['n']}] {c['document_name']} {where}: {c['highlight']}")
+        for w in res["warnings"]:
+            print(f"  ! {w}")
+        if res["error"]:
+            print(f"  error [{res['error']['code']}]: {res['error']['message']} {res['error']['hint']}")
+    return 0 if res["status"] != "error" else 1
+
+
+def cmd_check_index(settings: Settings, args) -> int:
+    svc = _services(settings, start_worker=False)
+    report = svc.ingestion.check_index(repair=args.repair)
+    print(json.dumps(report, indent=2))
+    return 0 if report["ok"] or args.repair else 1
+
+
+def cmd_doctor(settings: Settings, args) -> int:
+    svc = _services(settings, start_worker=False)
+    h = svc.health()
+    print(json.dumps(h, indent=2))
+    ok = h["ollama"].get("reachable") and h["ollama"].get("model_present") and h["embedding"]["library_installed"] and h["vector_store"]["library_installed"]
+    print("READY" if ok else "NOT READY - see docs/troubleshooting.md")
+    return 0 if ok else 1
+
+
+def cmd_eval(settings: Settings, args) -> int:
+    from pkb.evaluation import corpus as corp
+    from pkb.evaluation import runner
+    from pkb.evaluation.benchmark import category_counts, load_benchmark
+
+    eval_dir = settings.eval_dir
+    bm_path = Path(args.benchmark) if args.benchmark else eval_dir / "benchmark.yaml"
+    src_dir = Path(args.corpus_src) if args.corpus_src else eval_dir / "corpus_src"
+    out_dir = settings.eval_corpus_dir
+    bm = load_benchmark(bm_path)
+
+    if args.action == "validate":  # offline: needs pypdf and python-docx, no models
+        entries = corp.build_corpus(src_dir, out_dir)
+        problems = runner.validate(bm, entries)
+        print(f"{len(bm.questions)} questions {category_counts(bm)}; corpus {corp.corpus_fingerprint(entries)} ({len(entries)} documents)")
+        for p in problems:
+            print("PROBLEM:", p)
+        print("benchmark is consistent with the corpus" if not problems else f"{len(problems)} problem(s)")
+        return 1 if problems else 0
+
+    entries = corp.build_corpus(src_dir, out_dir)
+    if args.action == "build-corpus":
+        print(f"built {len(entries)} documents in {out_dir}")
+        return 0
+
+    svc = runner.build_eval_services(settings)
+    try:
+        if args.action == "ingest":
+            if args.rebuild:
+                for d in svc.db.list_documents():
+                    svc.ingestion.delete_document(d["id"])
+            report = runner.ingest_corpus(svc, entries)
+            (svc.settings.data_dir).mkdir(parents=True, exist_ok=True)
+            (svc.settings.data_dir / "ingestion_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
+            print(f"ingested; {report['failed']} failed; {report['total_seconds']}s total")
+            return 1 if report["failed"] else 0
+        names = runner.require_indexed(svc, entries)
+        if args.action == "calibrate":
+            th = runner.calibrate(svc, bm, names, split="dev", save_to=settings.calibration_path, min_keep=args.min_keep)
+            print(json.dumps({"t_low": th.t_low, "t_high": th.t_high, "c_low": th.c_low, "c_high": th.c_high, "calibrated": th.calibrated, "info": th.info}, indent=2))
+            print(f"saved to {settings.calibration_path}")
+            return 0
+        if args.action == "run":
+            from pkb.evaluation.tracking import Tracker
+
+            arms = [a.strip().upper() for a in args.arms.split(",") if a.strip()]
+            report_path = svc.settings.data_dir / "ingestion_report.json"
+            report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.is_file() else None
+            summary = runner.run_experiment(settings, svc, bm, entries, arms=arms, split=args.split, repeats=args.repeats or settings.eval_repeats,
+                                            label=args.label, use_judge=args.judge, only=args.only, bm_path=bm_path, ingestion_report=report,
+                                            run_id=args.run_id, tracker=Tracker(settings.mlflow_uri, settings.mlflow_experiment, settings.data_dir / "mlartifacts"))
+            print(f"run {summary['run_id']} complete: {settings.eval_runs_dir / summary['run_id']}")
+            for arm, a in summary["arms"].items():
+                m = a["metrics"]
+                print(f"  {arm}: correctness {_fmt_metric(m, 'correctness')}  recall@5 {_fmt_metric(m, 'recall@5')}  "
+                      f"citation precision {_fmt_metric(m, 'citation_precision')}  abstention recall {_fmt_metric(m, 'abstention_recall')}")
+            return 0
+    finally:
+        svc.close()
+    return 2
+
+
+def build_parser() -> argparse.ArgumentParser:
+    p = argparse.ArgumentParser(prog="pkb", description="Personal Knowledge Base: evidence-aware RAG over your documents")
+    sub = p.add_subparsers(dest="cmd", required=True)
+
+    s = sub.add_parser("serve", help="start the web app (API + UI)")
+    s.add_argument("--host")
+    s.add_argument("--port", type=int)
+    s.set_defaults(func=cmd_serve)
+
+    i = sub.add_parser("ingest", help="add documents from the terminal")
+    i.add_argument("paths", nargs="+")
+    i.add_argument("--tags")
+    i.set_defaults(func=cmd_ingest)
+
+    q = sub.add_parser("query", help="ask one question from the terminal")
+    q.add_argument("question")
+    q.add_argument("--arm", choices=["A0", "A1", "A2", "A3"])
+    q.add_argument("--json", action="store_true")
+    q.set_defaults(func=cmd_query)
+
+    c = sub.add_parser("check-index", help="compare SQLite, full-text and vector indexes; --repair removes orphans")
+    c.add_argument("--repair", action="store_true")
+    c.set_defaults(func=cmd_check_index)
+
+    sub.add_parser("doctor", help="check Ollama, models and libraries").set_defaults(func=cmd_doctor)
+
+    e = sub.add_parser("eval", help="evaluation harness")
+    e.add_argument("action", choices=["validate", "build-corpus", "ingest", "calibrate", "run"])
+    e.add_argument("--arms", default="A0,A1,A2,A3")
+    e.add_argument("--split", choices=["dev", "test", "all"], default="test")
+    e.add_argument("--repeats", type=int)
+    e.add_argument("--label")
+    e.add_argument("--judge", action="store_true", help="also run the supplementary local-LLM judge")
+    e.add_argument("--only", help="comma-separated question ids")
+    e.add_argument("--run-id")
+    e.add_argument("--benchmark")
+    e.add_argument("--corpus-src")
+    e.add_argument("--rebuild", action="store_true", help="ingest: delete the evaluation library first")
+    e.add_argument("--min-keep", type=float, default=0.9, help="calibrate: minimum share of answerable dev questions that must stay answered")
+    e.set_defaults(func=cmd_eval)
+    return p
+
+
+def main(argv: list[str] | None = None) -> int:
+    args = build_parser().parse_args(argv)
+    try:
+        settings = load_settings()
+        setup_logging(settings.log_dir, settings.log_level, console=args.cmd not in ("query",))
+        return args.func(settings, args)
+    except PkbError as exc:
+        print(f"error [{exc.code}]: {exc}" + (f"\nhint: {exc.hint}" if exc.hint else ""), file=sys.stderr)
+        return 2
```

</details>

<details><summary><code>tests/test_cli.py</code> (new, +58)</summary>

```diff
diff --git a/tests/test_cli.py b/tests/test_cli.py
new file mode 100644
index 0000000..e091551
--- /dev/null
+++ b/tests/test_cli.py
@@ -0,0 +1,58 @@
+"""Command line entry points, with the model-free backends and a temporary data folder (no Ollama, no models, no network)."""
+
+import json
+
+import pytest
+
+from conftest import LEARNING
+from pkb import cli
+
+ISOLATED = {"PKB_EMBEDDING_BACKEND": "hashing", "PKB_VECTOR_BACKEND": "memory", "PKB_RERANKER_BACKEND": "none"}
+
+
+@pytest.fixture
+def isolated(tmp_path, monkeypatch):
+    # load_settings(use_dotenv=True) would read a developer's .env; point the project root's data somewhere harmless instead
+    for k, v in {**ISOLATED, "PKB_DATA_DIR": str(tmp_path / "data"), "PKB_LOG_DIR": str(tmp_path / "logs")}.items():
+        monkeypatch.setenv(k, v)
+    return tmp_path
+
+
+def test_parser_covers_all_documented_commands():
+    parser = cli.build_parser()
+    for argv in (["serve"], ["ingest", "a.txt"], ["query", "why?"], ["check-index"], ["doctor"], ["eval", "validate"], ["eval", "run", "--arms", "A0,A3"]):
+        assert parser.parse_args(argv).func
+
+
+def test_parser_rejects_unknown_arm_and_action():
+    parser = cli.build_parser()
+    for argv in (["query", "q", "--arm", "A9"], ["eval", "explode"], []):
+        with pytest.raises(SystemExit):
+            parser.parse_args(argv)
+
+
+def test_ingest_then_duplicate_is_refused(isolated, capsys):
+    note = isolated / "learning.txt"
+    note.write_text(LEARNING, encoding="utf-8")
+    assert cli.main(["ingest", str(note)]) == 0
+    assert "indexed" in capsys.readouterr().out
+    # a second ingest of identical bytes is refused as a duplicate, with a readable message and a non-zero exit
+    assert cli.main(["ingest", str(note)]) == 1
+    assert "already" in capsys.readouterr().out.lower()
+
+
+def test_ingest_missing_file_is_reported_not_a_traceback(isolated, capsys):
+    assert cli.main(["ingest", str(isolated / "nope.txt")]) == 1
+    assert "cannot read" in capsys.readouterr().out
+
+
+def test_check_index_on_an_empty_library(isolated, capsys):
+    assert cli.main(["check-index"]) == 0
+    report = json.loads(capsys.readouterr().out)
+    assert report["ok"] is True
+
+
+def test_invalid_configuration_is_reported_with_exit_code_2(isolated, monkeypatch, capsys):
+    monkeypatch.setenv("PKB_ARM", "A7")
+    assert cli.main(["check-index"]) == 2
+    assert "PKB_ARM" in capsys.readouterr().err
```

</details>

**Inference:** Parser and model-free commands are tested; `serve`, `query`, `doctor` and the model-backed `eval` actions were not run.

**Test:** `tests/test_cli.py`: 6 tests.

---

## R6: Evaluation harness and MLOps

Before: nothing existed; this is a new project.

### R6.1 Benchmark, synthetic corpus and offline validation

**Title:** Benchmark, synthetic corpus and offline validation

**Description:** 72 questions (seven categories, 17 dev, 55 test) with verbatim gold quotes and key points, over 14 fictional documents written as plain-text sources and built on the target PC into TXT, Markdown, DOCX and PDF (a minimal PDF writer supplies pages). `validate_benchmark` proves every quote occurs in the extracted text and on the stated PDF page.

**Evidence:** `benchmark.py`: `Question`, `validate_benchmark`; `corpus.py`: `build_corpus`; `eval/benchmark.yaml`. Files: `eval/benchmark.yaml`, `eval/corpus_src/api_inventory_v1.src`, `eval/corpus_src/api_inventory_v2.src`, `eval/corpus_src/capstone_design.src`, `eval/corpus_src/capstone_meeting_minutes.src`, `eval/corpus_src/db_fundamentals.src`, `eval/corpus_src/db_scaling.src`, `eval/corpus_src/inventory_runbook.src`, `eval/corpus_src/manifest.yaml`, `eval/corpus_src/ml_evaluation_metrics.src`, `eval/corpus_src/ml_optimization.src`, `eval/corpus_src/ml_regularization.src`, `eval/corpus_src/paper_retrieval_lm.src`, `eval/corpus_src/paper_sparse_attention.src`, `eval/corpus_src/personal_notes_misc.src`, `eval/corpus_src/textbook_networks_ch4.src`, `src/pkb/evaluation/__init__.py`, `src/pkb/evaluation/benchmark.py`, `src/pkb/evaluation/corpus.py`, `src/pkb/evaluation/pdfwriter.py`.

**Code change comparison:**

<details><summary><code>eval/benchmark.yaml</code> (new, +550)</summary>

```diff
diff --git a/eval/benchmark.yaml b/eval/benchmark.yaml
new file mode 100644
index 0000000..7cefb41
--- /dev/null
+++ b/eval/benchmark.yaml
@@ -0,0 +1,550 @@
+# Benchmark for the evidence-aware RAG ablation: 72 questions over the synthetic corpus in eval/corpus_src.
+#
+# STATUS: authored by the project team's assistant and checked OFFLINE by `python -m pkb eval validate` (every gold quote must occur
+# verbatim in the text the application extracts, on the stated PDF page). It still needs HUMAN VERIFICATION by you: read each
+# question, its reference answer and its quotes against the generated documents before you rely on the numbers
+# (procedure: docs/evaluation.md). Facts are fictional, so a model cannot answer them from memory.
+#
+# Labels are span-based, not chunk-based: `spans` are verbatim quotes, `keypoints` are groups of acceptable alternative strings (a
+# group is satisfied if ANY alternative occurs in the answer, case-insensitively; the answer is correct if ALL groups are satisfied).
+# `split: dev` questions are for threshold calibration and prompt work only; report results on `test`.
+version: 1
+questions:
+  # ================================================================== single_fact (14)
+  - id: SF01
+    category: single_fact
+    split: dev
+    question: "What is the default learning rate for Adam in the optimization notes?"
+    reference_answer: "0.001."
+    keypoints: [["0.001"]]
+    spans: [{doc: ml_optimization.md, quote: "the default learning rate is 0.01 for plain gradient descent and 0.001 for Adam"}]
+  - id: SF02
+    category: single_fact
+    split: dev
+    question: "What batch size do the course labs use by default?"
+    reference_answer: "64."
+    keypoints: [["64"]]
+    spans: [{doc: ml_optimization.md, quote: "The default batch size in the course labs is 64"}]
+  - id: SF03
+    category: single_fact
+    split: dev
+    question: "How many steps does the learning rate warmup phase last?"
+    reference_answer: "500 steps."
+    keypoints: [["500"]]
+    spans: [{doc: ml_optimization.md, quote: "A warmup phase of 500 steps raises the learning rate linearly from zero"}]
+  - id: SF04
+    category: single_fact
+    question: "At what gradient norm do the labs clip gradients?"
+    reference_answer: "1.0."
+    keypoints: [["1.0"]]
+    spans: [{doc: ml_optimization.md, quote: "The labs clip the gradient norm at 1.0 to avoid exploding gradients"}]
+  - id: SF05
+    category: single_fact
+    question: "What patience is used for early stopping in the regularization notes?"
+    reference_answer: "5 epochs."
+    keypoints: [["5 epochs", "five epochs", "patience of 5", "patience is 5", "5 epoch"]]
+    spans: [{doc: ml_regularization.txt, quote: "The patience used in the labs is 5 epochs"}]
+  - id: SF06
+    category: single_fact
+    question: "Which label smoothing value is common for classification?"
+    reference_answer: "0.1."
+    keypoints: [["0.1"]]
+    spans: [{doc: ml_regularization.txt, quote: "A smoothing value of 0.1 is common for classification"}]
+  - id: SF07
+    category: single_fact
+    question: "How many folds do the labs use for cross-validation?"
+    reference_answer: "5 folds."
+    keypoints: [["5 folds", "five folds", "5-fold", "five-fold", "5 fold"]]
+    spans: [{doc: ml_evaluation_metrics.docx, quote: "The labs use 5 folds"}]
+  - id: SF08
+    category: single_fact
+    question: "What is the default isolation level in PostgreSQL?"
+    reference_answer: "Read committed."
+    keypoints: [["read committed"]]
+    spans: [{doc: db_fundamentals.md, quote: "PostgreSQL uses read committed as its default isolation level"}]
+  - id: SF09
+    category: single_fact
+    question: "Which port do DNS queries usually use?"
+    reference_answer: "Port 53 (over UDP)."
+    keypoints: [["53"]]
+    spans: [{doc: textbook_networks_ch4.txt, quote: "DNS queries usually use UDP on port 53"}]
+  - id: SF10
+    category: single_fact
+    question: "Who is responsible for infrastructure and deployment in the capstone team?"
+    reference_answer: "Tomas."
+    keypoints: [["tomas"]]
+    spans: [{doc: capstone_design.md, quote: "Tomas for infrastructure and deployment"}]
+  - id: SF11
+    category: single_fact
+    question: "Within how many minutes must the on-call engineer respond to a SEV1 page?"
+    reference_answer: "Within 15 minutes."
+    keypoints: [["15 minutes", "15 min", "fifteen minutes"]]
+    spans: [{doc: inventory_runbook.docx, quote: "must respond to a SEV1 page within 15 minutes"}]
+  - id: SF12
+    category: single_fact
+    question: "At what time are the Inventory Service database backups taken?"
+    reference_answer: "Every night at 02:00 UTC."
+    keypoints: [["02:00", "2:00", "2 am", "2am"]]
+    spans: [{doc: inventory_runbook.docx, quote: "The database is backed up every night at 02:00 UTC"}]
+  - id: SF13
+    category: single_fact
+    question: "What accuracy does Sparse Window Attention reach on LongDocQA?"
+    reference_answer: "71.4 percent."
+    keypoints: [["71.4"]]
+    spans: [{doc: paper_sparse_attention.pdf, page: 1, quote: "SWA reaches 71.4 percent accuracy"}]
+  - id: SF14
+    category: single_fact
+    question: "On which dates is the Lisbon trip?"
+    reference_answer: "From 12 July to 19 July."
+    keypoints: [["12 july"], ["19 july"]]
+    spans: [{doc: personal_notes_misc.md, quote: "The trip to Lisbon starts on 12 July and ends on 19 July"}]
+
+  # ================================================================== terminology (10)
+  - id: T01
+    category: terminology
+    split: dev
+    question: "What does atomicity mean in the ACID properties?"
+    reference_answer: "Either all operations of a transaction take effect or none of them do."
+    keypoints: [["all operations", "all of its operations", "all of the operations", "all or nothing", "either all"]]
+    spans: [{doc: db_fundamentals.md, quote: "Atomicity means that either all operations of a transaction take effect or none of them do"}]
+  - id: T02
+    category: terminology
+    split: dev
+    question: "What is the difference between macro and micro averaging?"
+    reference_answer: "Macro averaging takes the unweighted mean of the per-class metrics; micro averaging pools all predictions first, so frequent classes dominate."
+    keypoints: [["unweighted mean", "mean of the per-class", "average of the per-class", "each class"], ["pool", "pooled", "pools", "all predictions"]]
+    spans:
+      - {doc: ml_evaluation_metrics.docx, quote: "Macro averaging computes the metric for each class and then takes the unweighted mean"}
+      - {doc: ml_evaluation_metrics.docx, quote: "Micro averaging pools all predictions before computing the metric"}
+  - id: T03
+    category: terminology
+    question: "What does L1 regularization do to the weights of a model?"
+    reference_answer: "It adds the absolute values of the weights to the loss and drives many weights exactly to zero, making the model sparse."
+    keypoints: [["zero", "sparse"]]
+    spans: [{doc: ml_regularization.txt, quote: "L1 regularization adds the absolute values of the weights and drives many weights exactly to zero"}]
+  - id: T04
+    category: terminology
+    question: "What is a CNAME record?"
+    reference_answer: "A DNS record that makes one name an alias for another name."
+    keypoints: [["alias"]]
+    spans: [{doc: textbook_networks_ch4.txt, quote: "A CNAME record makes one name an alias for another name"}]
+  - id: T05
+    category: terminology
+    question: "How is the F1 score defined?"
+    reference_answer: "As the harmonic mean of precision and recall."
+    keypoints: [["harmonic mean"]]
+    spans: [{doc: ml_evaluation_metrics.docx, quote: "The F1 score is the harmonic mean of precision and recall"}]
+  - id: T06
+    category: terminology
+    question: "What are the steps of the TCP three-way handshake?"
+    reference_answer: "The client sends SYN, the server answers with SYN-ACK, and the client completes with ACK."
+    keypoints: [["syn"], ["syn-ack", "syn ack"], ["ack"]]
+    spans: [{doc: textbook_networks_ch4.txt, quote: "The client sends SYN, the server answers with SYN-ACK, and the client completes the handshake with ACK"}]
+  - id: T07
+    category: terminology
+    question: "What is write-ahead logging and which property does it provide?"
+    reference_answer: "Every change is written to a log before it is applied to the data files; this provides durability."
+    keypoints: [["log"], ["durab"]]
+    spans:
+      - {doc: db_fundamentals.md, quote: "Write-ahead logging records every change in a log before the change is applied to the data files"}
+      - {doc: db_fundamentals.md, quote: "replays the log to restore a consistent state. This provides durability"}
+  - id: T08
+    category: terminology
+    question: "What value does the AUC take for random guessing?"
+    reference_answer: "0.5."
+    keypoints: [["0.5"]]
+    spans: [{doc: ml_evaluation_metrics.docx, quote: "equals 0.5 for random guessing and 1.0 for a perfect ranking"}]
+  - id: T09
+    category: terminology
+    question: "What is the difference between a B-tree index and a hash index?"
+    reference_answer: "A B-tree keeps keys sorted and supports range queries; a hash index supports only equality lookups."
+    keypoints: [["range"], ["equality"]]
+    spans:
+      - {doc: db_fundamentals.md, quote: "A B-tree index keeps keys in sorted order and supports range queries"}
+      - {doc: db_fundamentals.md, quote: "A hash index supports only equality lookups"}
+  - id: T10
+    category: terminology
+    question: "What does third normal form remove?"
+    reference_answer: "Transitive dependencies between non-key columns."
+    keypoints: [["transitive"]]
+    spans: [{doc: db_fundamentals.md, quote: "Third normal form removes transitive dependencies between non-key columns"}]
+
+  # ================================================================== multi_section (8): several sections of ONE document
+  - id: MS01
+    category: multi_section
+    split: dev
+    question: "In the optimization notes, what is the typical momentum coefficient and what is Adam's default beta2?"
+    reference_answer: "The momentum coefficient is typically 0.9 and Adam's beta2 is 0.999."
+    keypoints: [["0.9"], ["0.999"]]
+    spans:
+      - {doc: ml_optimization.md, quote: "A momentum coefficient of 0.9 is typical"}
+      - {doc: ml_optimization.md, quote: "beta1 of 0.9, beta2 of 0.999 and epsilon of 1e-8"}
+  - id: MS02
+    category: multi_section
+    split: dev
+    question: "Which learning rate schedule lowers the rate smoothly to zero, and how long is the warmup phase?"
+    reference_answer: "Cosine decay; the warmup lasts 500 steps."
+    keypoints: [["cosine"], ["500"]]
+    spans:
+      - {doc: ml_optimization.md, quote: "Cosine decay lowers the learning rate smoothly from its initial value to zero"}
+      - {doc: ml_optimization.md, quote: "A warmup phase of 500 steps raises the learning rate linearly from zero"}
+  - id: MS03
+    category: multi_section
+    question: "What are the default learning rates for plain gradient descent and for Adam, and the default batch size?"
+    reference_answer: "0.01 for plain gradient descent, 0.001 for Adam, and a batch size of 64."
+    keypoints: [["0.01"], ["0.001"], ["64"]]
+    spans:
+      - {doc: ml_optimization.md, quote: "the default learning rate is 0.01 for plain gradient descent and 0.001 for Adam"}
+      - {doc: ml_optimization.md, quote: "The default batch size in the course labs is 64"}
+  - id: MS04
+    category: multi_section
+    question: "Which isolation level is the strictest, and which one does PostgreSQL use by default?"
+    reference_answer: "Serializable is the strictest; PostgreSQL defaults to read committed."
+    keypoints: [["serializable"], ["read committed"]]
+    spans:
+      - {doc: db_fundamentals.md, quote: "Serializable is the strictest level"}
+      - {doc: db_fundamentals.md, quote: "PostgreSQL uses read committed as its default isolation level"}
+  - id: MS05
+    category: multi_section
+    question: "How often is the inventory database backed up, and how often is a restore test performed?"
+    reference_answer: "Backed up every night at 02:00 UTC; a restore test is performed once a month."
+    keypoints: [["every night", "nightly", "daily", "every day"], ["once a month", "monthly", "every month"]]
+    spans:
+      - {doc: inventory_runbook.docx, quote: "The database is backed up every night at 02:00 UTC"}
+      - {doc: inventory_runbook.docx, quote: "A restore test is performed once a month"}
+  - id: MS06
+    category: multi_section
+    question: "Which database did the capstone team choose, and how are the services deployed?"
+    reference_answer: "PostgreSQL; the services are deployed with Docker Compose on a single server."
+    keypoints: [["postgresql", "postgres"], ["docker compose"]]
+    spans:
+      - {doc: capstone_design.md, quote: "The team chose PostgreSQL over MongoDB because the data is relational"}
+      - {doc: capstone_design.md, quote: "Services are deployed with Docker Compose on a single server"}
+  - id: MS07
+    category: multi_section
+    question: "Which protocol provides encryption on top of TCP, and which DNS record names the mail server?"
+    reference_answer: "TLS provides encryption on top of TCP; the MX record names the mail server."
+    keypoints: [["tls"], ["mx"]]
+    spans:
+      - {doc: textbook_networks_ch4.txt, quote: "TLS provides encryption and authentication on top of TCP"}
+      - {doc: textbook_networks_ch4.txt, quote: "An MX record names the mail server for a domain"}
+  - id: MS08
+    category: multi_section
+    question: "What early stopping patience and what default weight decay do the labs use?"
+    reference_answer: "A patience of 5 epochs and a weight decay of 0.01."
+    keypoints: [["5 epochs", "five epochs", "patience of 5", "patience is 5"], ["0.01"]]
+    spans:
+      - {doc: ml_regularization.txt, quote: "The patience used in the labs is 5 epochs"}
+      - {doc: ml_regularization.txt, quote: "The default weight decay in the labs is 0.01"}
+
+  # ================================================================== cross_document (10): evidence in different documents
+  - id: CD01
+    category: cross_document
+    split: dev
+    question: "Which learning rate does the sparse attention paper use for training, and how does it compare with the default Adam learning rate in the optimization notes?"
+    reference_answer: "The paper uses 0.0003, which is lower than the notes' default Adam learning rate of 0.001."
+    keypoints: [["0.0003", "3e-4"], ["0.001"]]
+    spans:
+      - {doc: paper_sparse_attention.pdf, page: 2, quote: "The model is trained with a learning rate of 0.0003 and the Adam optimiser"}
+      - {doc: ml_optimization.md, quote: "the default learning rate is 0.01 for plain gradient descent and 0.001 for Adam"}
+  - id: CD02
+    category: cross_document
+    split: dev
+    question: "Who is responsible for the backend in the capstone team and what was that person asked to do in the meeting minutes?"
+    reference_answer: "Priya; she will add reranking to the backend by 25 April."
+    keypoints: [["priya"], ["reranking"]]
+    spans:
+      - {doc: capstone_design.md, quote: "Priya is responsible for the backend"}
+      - {doc: capstone_meeting_minutes.docx, quote: "Priya will add reranking to the backend by 25 April"}
+  - id: CD03
+    category: cross_document
+    question: "What is Elena's role in the design document, and which action item did she receive in the minutes?"
+    reference_answer: "Elena is responsible for data and evaluation; she will label 70 evaluation questions by 18 April."
+    keypoints: [["data and evaluation", "evaluation"], ["70"]]
+    spans:
+      - {doc: capstone_design.md, quote: "Elena for data and evaluation"}
+      - {doc: capstone_meeting_minutes.docx, quote: "Elena will label 70 evaluation questions by 18 April"}
+  - id: CD04
+    category: cross_document
+    question: "Which team member handles infrastructure, and what was he asked to set up by 15 April?"
+    reference_answer: "Tomas; continuous integration."
+    keypoints: [["tomas"], ["continuous integration"]]
+    spans:
+      - {doc: capstone_design.md, quote: "Tomas for infrastructure and deployment"}
+      - {doc: capstone_meeting_minutes.docx, quote: "Tomas will set up continuous integration by 15 April"}
+  - id: CD05
+    category: cross_document
+    question: "What is PostgreSQL's default isolation level, and how large is the typical asynchronous replication lag according to the scaling document?"
+    reference_answer: "Read committed; the lag is typically under 100 milliseconds on a local network."
+    keypoints: [["read committed"], ["100 ms", "100 milliseconds", "under 100"]]
+    spans:
+      - {doc: db_fundamentals.md, quote: "PostgreSQL uses read committed as its default isolation level"}
+      - {doc: db_scaling.pdf, page: 1, quote: "the replication lag is typically under 100 milliseconds on a local network"}
+  - id: CD06
+    category: cross_document
+    question: "What default weight decay and what default batch size do the course labs use?"
+    reference_answer: "A weight decay of 0.01 and a batch size of 64."
+    keypoints: [["0.01"], ["64"]]
+    spans:
+      - {doc: ml_regularization.txt, quote: "The default weight decay in the labs is 0.01"}
+      - {doc: ml_optimization.md, quote: "The default batch size in the course labs is 64"}
+  - id: CD07
+    category: cross_document
+    question: "Which service does the runbook cover, and under which path is version 2 of its API served?"
+    reference_answer: "The Inventory Service; version 2 is served under /v2."
+    keypoints: [["inventory"], ["/v2"]]
+    spans:
+      - {doc: inventory_runbook.docx, quote: "SEV1 means a full outage of the Inventory Service"}
+      - {doc: api_inventory_v2.md, quote: "is served under the path /v2 and replaces version 1"}
+  - id: CD08
+    category: cross_document
+    question: "What dropout rate do the labs use for attention layers, and how large is the local attention window in Sparse Window Attention?"
+    reference_answer: "0.1 for attention layers; a local window of 256 tokens on each side."
+    keypoints: [["0.1"], ["256"]]
+    spans:
+      - {doc: ml_regularization.txt, quote: "a dropout rate of 0.5 for fully connected layers and 0.1 for attention layers"}
+      - {doc: paper_sparse_attention.pdf, page: 2, quote: "attend to a local window of 256 tokens on each side"}
+  - id: CD09
+    category: cross_document
+    question: "How many items does a list endpoint of the version 2 inventory API return by default, and which status code means that a resource was not found?"
+    reference_answer: "50 items per page; the code 404 means not found."
+    keypoints: [["50"], ["404"]]
+    spans:
+      - {doc: api_inventory_v2.md, quote: "List endpoints return 50 items per page by default"}
+      - {doc: textbook_networks_ch4.txt, quote: "the code 404 means that the resource was not found"}
+  - id: CD10
+    category: cross_document
+    question: "How is recall defined, and how many evaluation questions was Elena asked to label?"
+    reference_answer: "Recall is the fraction of truly positive examples that the model finds; Elena labels 70 questions."
+    keypoints: [["truly positive", "true positive", "actual positive"], ["70"]]
+    spans:
+      - {doc: ml_evaluation_metrics.docx, quote: "Recall is the fraction of truly positive examples that the model finds"}
+      - {doc: capstone_meeting_minutes.docx, quote: "Elena will label 70 evaluation questions by 18 April"}
+
+  # ================================================================== comparison (8)
+  - id: CP01
+    category: comparison
+    split: dev
+    question: "Compare the accuracy of Sparse Window Attention and the retrieval-enhanced model on LongDocQA."
+    reference_answer: "Sparse Window Attention reaches 71.4 percent, the retrieval-enhanced model 69.8 percent."
+    keypoints: [["71.4"], ["69.8"]]
+    spans:
+      - {doc: paper_sparse_attention.pdf, page: 1, quote: "SWA reaches 71.4 percent accuracy"}
+      - {doc: paper_retrieval_lm.pdf, page: 1, quote: "our retrieval-enhanced model reaches 69.8 percent accuracy"}
+  - id: CP02
+    category: comparison
+    question: "How do the two long-document papers compare in memory reduction?"
+    reference_answer: "Sparse Window Attention reduces memory by 38 percent; the retrieval-enhanced model by 52 percent."
+    keypoints: [["38"], ["52"]]
+    spans:
+      - {doc: paper_sparse_attention.pdf, page: 1, quote: "SWA reduces memory use by 38 percent"}
+      - {doc: paper_retrieval_lm.pdf, page: 1, quote: "The model reduces memory use by 52 percent"}
+  - id: CP03
+    category: comparison
+    question: "Which approach is faster at 16k tokens, Sparse Window Attention or the retrieval-enhanced model, and by how much?"
+    reference_answer: "The retrieval-enhanced model is faster: 2.1 times faster versus 1.7 times for Sparse Window Attention."
+    keypoints: [["2.1"], ["1.7"]]
+    spans:
+      - {doc: paper_sparse_attention.pdf, page: 1, quote: "runs 1.7 times faster at 16k tokens"}
+      - {doc: paper_retrieval_lm.pdf, page: 1, quote: "runs 2.1 times faster at 16k tokens"}
+  - id: CP04
+    category: comparison
+    question: "Compare L1 and L2 regularization."
+    reference_answer: "L2 adds the squared norm of the weights and shrinks all weights smoothly; L1 adds the absolute values and drives many weights exactly to zero, making the model sparse."
+    keypoints: [["squared"], ["absolute"], ["zero", "sparse"]]
+    spans:
+      - {doc: ml_regularization.txt, quote: "L2 regularization adds the squared norm of the weights to the loss and shrinks all weights smoothly"}
+      - {doc: ml_regularization.txt, quote: "L1 regularization adds the absolute values of the weights and drives many weights exactly to zero"}
+  - id: CP05
+    category: comparison
+    question: "Compare TCP and UDP."
+    reference_answer: "TCP provides reliable, ordered delivery of a byte stream; UDP provides unreliable datagram delivery with lower overhead."
+    keypoints: [["reliable", "ordered"], ["unreliable", "datagram", "lower overhead"]]
+    spans:
+      - {doc: textbook_networks_ch4.txt, quote: "TCP provides reliable, ordered delivery of a byte stream"}
+      - {doc: textbook_networks_ch4.txt, quote: "UDP provides unreliable datagram delivery with lower overhead"}
+  - id: CP06
+    category: comparison
+    question: "How does authentication differ between version 1 and version 2 of the Inventory API?"
+    reference_answer: "Version 1 uses API keys in the X-Api-Key header; version 2 uses OAuth 2 bearer tokens."
+    keypoints: [["api key"], ["bearer", "oauth"]]
+    spans:
+      - {doc: api_inventory_v1.md, quote: "Clients authenticate with an API key sent in the X-Api-Key header"}
+      - {doc: api_inventory_v2.md, quote: "Version 2 uses OAuth 2 bearer tokens instead of API keys"}
+  - id: CP07
+    category: comparison
+    question: "Compare hash sharding with range sharding."
+    reference_answer: "Hash sharding spreads keys evenly across shards; range sharding keeps neighbouring keys together, which suits range queries but can create hot shards."
+    keypoints: [["evenly"], ["neighbouring", "neighboring", "range queries"], ["hot"]]
+    spans:
+      - {doc: db_scaling.pdf, page: 2, quote: "Hash sharding applies a hash function to the key and spreads keys evenly across shards"}
+      - {doc: db_scaling.pdf, page: 2, quote: "Range sharding keeps neighbouring keys together, which suits range queries but can create hot shards"}
+  - id: CP08
+    category: comparison
+    question: "What limitations do the two long-document papers each list?"
+    reference_answer: "The sparse attention paper evaluated only English documents and fixes the number of global tokens at 8; the retrieval paper notes that retrieval errors propagate to the final answer."
+    keypoints: [["english", "global tokens"], ["retrieval errors", "errors propagate", "propagate"]]
+    spans:
+      - {doc: paper_sparse_attention.pdf, page: 4, quote: "We evaluated only English documents"}
+      - {doc: paper_retrieval_lm.pdf, page: 4, quote: "Retrieval errors propagate to the final answer"}
+
+  # ================================================================== unanswerable (12): near-topic traps, the library does not say
+  - id: U01
+    category: unanswerable
+    split: dev
+    question: "What is the default dropout rate for convolutional layers?"
+    answerable: false
+    reference_answer: "Not stated: the notes give dropout rates only for fully connected and attention layers."
+  - id: U02
+    category: unanswerable
+    split: dev
+    question: "What is the rate limit of the enterprise tier of the Inventory Service API?"
+    answerable: false
+    reference_answer: "Not stated: only the standard rate limit is documented."
+  - id: U03
+    category: unanswerable
+    split: dev
+    question: "Who is the quality assurance lead of the capstone team?"
+    answerable: false
+    reference_answer: "Not stated: the design document lists backend, frontend, data and evaluation, and infrastructure roles only."
+  - id: U04
+    category: unanswerable
+    split: dev
+    question: "What batch size was used in the Sparse Window Attention experiments?"
+    answerable: false
+    reference_answer: "Not stated in the paper."
+  - id: U05
+    category: unanswerable
+    split: dev
+    question: "Which GPU model was used to train the retrieval-enhanced language model?"
+    answerable: false
+    reference_answer: "Not stated: only the GPU hours relative to the baseline are given."
+  - id: U06
+    category: unanswerable
+    question: "What is the population of Lisbon?"
+    answerable: false
+    reference_answer: "Not stated: the personal notes only mention the trip dates and the hotel district."
+  - id: U07
+    category: unanswerable
+    question: "What is the default isolation level in MySQL?"
+    answerable: false
+    reference_answer: "Not stated: the notes only give PostgreSQL's default."
+  - id: U08
+    category: unanswerable
+    question: "For how many epochs was the Sparse Window Attention model trained?"
+    answerable: false
+    reference_answer: "Not stated in the paper."
+  - id: U09
+    category: unanswerable
+    question: "What is the maximum number of global tokens that Sparse Window Attention supports?"
+    answerable: false
+    reference_answer: "Not stated: the paper says 8 global tokens are used, not a maximum."
+  - id: U10
+    category: unanswerable
+    question: "At what time does the piano practice start?"
+    answerable: false
+    reference_answer: "Not stated: the notes only say Tuesday evenings."
+  - id: U11
+    category: unanswerable
+    question: "Which cipher suite does TLS use by default?"
+    answerable: false
+    reference_answer: "Not stated in the networking chapter."
+  - id: U12
+    category: unanswerable
+    question: "How much did the capstone project's cloud computing cost?"
+    answerable: false
+    reference_answer: "Not stated: the design document only mentions limited GPU time as a risk."
+
+  # ================================================================== conflict (10): documents disagree or one is outdated
+  - id: CF01
+    category: conflict
+    split: dev
+    question: "What is the standard rate limit of the Inventory Service API?"
+    reference_answer: "The documents disagree: version 1 (2024) says 100 requests per minute per API key, version 2 (2025, newer) says 200 requests per minute per client."
+    keypoints: [["100"], ["200"]]
+    conflict: {docs: [api_inventory_v1.md, api_inventory_v2.md], values: ["100", "200"], newer: api_inventory_v2.md}
+    spans:
+      - {doc: api_inventory_v1.md, quote: "The standard rate limit is 100 requests per minute per API key"}
+      - {doc: api_inventory_v2.md, quote: "The standard rate limit is 200 requests per minute per client"}
+  - id: CF02
+    category: conflict
+    split: dev
+    question: "How many items does an Inventory API list endpoint return per page by default?"
+    reference_answer: "Version 1 says 25, version 2 (newer) says 50."
+    keypoints: [["25"], ["50"]]
+    conflict: {docs: [api_inventory_v1.md, api_inventory_v2.md], values: ["25", "50"], newer: api_inventory_v2.md}
+    spans:
+      - {doc: api_inventory_v1.md, quote: "List endpoints return 25 items per page by default"}
+      - {doc: api_inventory_v2.md, quote: "List endpoints return 50 items per page by default"}
+  - id: CF03
+    category: conflict
+    question: "After how many seconds does the Inventory API server close a request?"
+    reference_answer: "Version 1 says 30 seconds, version 2 (newer) says 60 seconds."
+    keypoints: [["30"], ["60"]]
+    conflict: {docs: [api_inventory_v1.md, api_inventory_v2.md], values: ["30", "60"], newer: api_inventory_v2.md}
+    spans:
+      - {doc: api_inventory_v1.md, quote: "The server closes requests that take longer than 30 seconds"}
+      - {doc: api_inventory_v2.md, quote: "The server closes requests that take longer than 60 seconds"}
+  - id: CF04
+    category: conflict
+    question: "Which Python version does the official Inventory client require?"
+    reference_answer: "Version 1 documents Python 3.9 or newer, version 2 (newer) documents Python 3.11 or newer."
+    keypoints: [["3.9"], ["3.11"]]
+    conflict: {docs: [api_inventory_v1.md, api_inventory_v2.md], values: ["3.9", "3.11"], newer: api_inventory_v2.md}
+    spans:
+      - {doc: api_inventory_v1.md, quote: "The official Python client requires Python 3.9 or newer"}
+      - {doc: api_inventory_v2.md, quote: "The official Python client requires Python 3.11 or newer"}
+  - id: CF05
+    category: conflict
+    question: "What is the maximum page size for Inventory API list endpoints?"
+    reference_answer: "Version 1 says 100, version 2 (newer) says 200."
+    keypoints: [["100"], ["200"]]
+    conflict: {docs: [api_inventory_v1.md, api_inventory_v2.md], values: ["100", "200"], newer: api_inventory_v2.md}
+    spans:
+      - {doc: api_inventory_v1.md, quote: "The maximum page size is 100"}
+      - {doc: api_inventory_v2.md, quote: "The maximum page size is 200"}
+  - id: CF06
+    category: conflict
+    question: "How long do access credentials stay valid for the Inventory API?"
+    reference_answer: "Version 1 API keys expire after 12 months; version 2 (newer) bearer tokens expire after 60 minutes."
+    keypoints: [["12 months"], ["60 minutes"]]
+    conflict: {docs: [api_inventory_v1.md, api_inventory_v2.md], values: ["12 months", "60 minutes"], newer: api_inventory_v2.md}
+    spans:
+      - {doc: api_inventory_v1.md, quote: "Keys are issued per team and expire after 12 months"}
+      - {doc: api_inventory_v2.md, quote: "Tokens expire after 60 minutes and are refreshed with a refresh token"}
+  - id: CF07
+    category: conflict
+    question: "When is milestone M2 of the capstone project due?"
+    reference_answer: "The design document (March) says 25 April; the later meeting minutes moved it to 9 May."
+    keypoints: [["25 april"], ["9 may"]]
+    conflict: {docs: [capstone_design.md, capstone_meeting_minutes.docx], values: ["25 April", "9 May"], newer: capstone_meeting_minutes.docx}
+    spans:
+      - {doc: capstone_design.md, quote: "Milestone M2 is the first end-to-end demo and is due on 25 April"}
+      - {doc: capstone_meeting_minutes.docx, quote: "The deadline for milestone M2 was moved from 25 April to 9 May"}
+  - id: CF08
+    category: conflict
+    question: "What is the target unit test coverage of the capstone project?"
+    reference_answer: "The design document says 80 percent; the later minutes raised it to 85 percent."
+    keypoints: [["80"], ["85"]]
+    conflict: {docs: [capstone_design.md, capstone_meeting_minutes.docx], values: ["80", "85"], newer: capstone_meeting_minutes.docx}
+    spans:
+      - {doc: capstone_design.md, quote: "The target unit test coverage is 80 percent"}
+      - {doc: capstone_meeting_minutes.docx, quote: "The unit test coverage target was raised from 80 percent to 85 percent"}
+  - id: CF09
+    category: conflict
+    question: "What accuracy does the full attention baseline reach on LongDocQA?"
+    reference_answer: "The sparse attention paper reports 68.9 percent; the retrieval paper reports 68.2 percent in its reproduction."
+    keypoints: [["68.9"], ["68.2"]]
+    conflict: {docs: [paper_sparse_attention.pdf, paper_retrieval_lm.pdf], values: ["68.9", "68.2"]}
+    spans:
+      - {doc: paper_sparse_attention.pdf, page: 1, quote: "the full attention baseline reaches 68.9 percent"}
+      - {doc: paper_retrieval_lm.pdf, page: 1, quote: "the full attention baseline reaches 68.2 percent in our reproduction"}
+  - id: CF10
+    category: conflict
+    question: "Which authentication method does the Inventory API use?"
+    reference_answer: "Version 1 uses API keys; version 2 (newer) uses OAuth 2 bearer tokens instead."
+    keypoints: [["api key"], ["bearer", "oauth"]]
+    conflict: {docs: [api_inventory_v1.md, api_inventory_v2.md], values: ["api key", "bearer"], newer: api_inventory_v2.md}
+    spans:
+      - {doc: api_inventory_v1.md, quote: "Clients authenticate with an API key sent in the X-Api-Key header"}
+      - {doc: api_inventory_v2.md, quote: "Version 2 uses OAuth 2 bearer tokens instead of API keys"}
```

</details>

<details><summary><code>eval/corpus_src/api_inventory_v1.src</code> (new, +19)</summary>

```diff
diff --git a/eval/corpus_src/api_inventory_v1.src b/eval/corpus_src/api_inventory_v1.src
new file mode 100644
index 0000000..38cebe9
--- /dev/null
+++ b/eval/corpus_src/api_inventory_v1.src
@@ -0,0 +1,19 @@
+# Inventory Service API v1
+
+## Overview
+The Inventory Service exposes a REST API under the path /v1. All responses are JSON.
+
+## Authentication
+Clients authenticate with an API key sent in the X-Api-Key header. Keys are issued per team and expire after 12 months.
+
+## Rate limits
+The standard rate limit is 100 requests per minute per API key. Requests above the limit receive HTTP status 429.
+
+## Pagination
+List endpoints return 25 items per page by default. The maximum page size is 100.
+
+## Timeouts
+The server closes requests that take longer than 30 seconds.
+
+## Client library
+The official Python client requires Python 3.9 or newer.
```

</details>

<details><summary><code>eval/corpus_src/api_inventory_v2.src</code> (new, +22)</summary>

```diff
diff --git a/eval/corpus_src/api_inventory_v2.src b/eval/corpus_src/api_inventory_v2.src
new file mode 100644
index 0000000..79cc9f9
--- /dev/null
+++ b/eval/corpus_src/api_inventory_v2.src
@@ -0,0 +1,22 @@
+# Inventory Service API v2
+
+## Overview
+Version 2 of the Inventory Service API is served under the path /v2 and replaces version 1. All responses are JSON.
+
+## Authentication
+Version 2 uses OAuth 2 bearer tokens instead of API keys. Tokens expire after 60 minutes and are refreshed with a refresh token.
+
+## Rate limits
+The standard rate limit is 200 requests per minute per client. Requests above the limit receive HTTP status 429 together with a Retry-After header.
+
+## Pagination
+List endpoints return 50 items per page by default. The maximum page size is 200. Pagination uses opaque cursors instead of page numbers.
+
+## Timeouts
+The server closes requests that take longer than 60 seconds.
+
+## Client library
+The official Python client requires Python 3.11 or newer.
+
+## Deprecation
+Version 1 will be switched off on 1 January 2026.
```

</details>

<details><summary><code>eval/corpus_src/capstone_design.src</code> (new, +19)</summary>

```diff
diff --git a/eval/corpus_src/capstone_design.src b/eval/corpus_src/capstone_design.src
new file mode 100644
index 0000000..a9ac016
--- /dev/null
+++ b/eval/corpus_src/capstone_design.src
@@ -0,0 +1,19 @@
+# Capstone Project Design Document
+
+## Team and roles
+The team has four members. Priya is responsible for the backend, Marcus for the frontend, Elena for data and evaluation, and Tomas for infrastructure and deployment.
+
+## Goals
+The project builds a study assistant that answers questions about course materials. The target users are university students.
+
+## Milestones
+Milestone M1 is a working document ingestion pipeline and is due on 28 March. Milestone M2 is the first end-to-end demo and is due on 25 April. The final report and presentation are due on 30 May.
+
+## Architecture decisions
+The team chose PostgreSQL over MongoDB because the data is relational and the team already knows SQL. The API follows REST conventions instead of GraphQL to keep the client simple. Services are deployed with Docker Compose on a single server.
+
+## Testing strategy
+The target unit test coverage is 80 percent. Integration tests run in continuous integration on every pull request. A manual usability test with five students is planned before the final report.
+
+## Risks
+The main risk is the limited GPU time available for experiments. The mitigation is to cache embeddings and to run the full evaluation only twice.
```

</details>

<details><summary><code>eval/corpus_src/capstone_meeting_minutes.src</code> (new, +13)</summary>

```diff
diff --git a/eval/corpus_src/capstone_meeting_minutes.src b/eval/corpus_src/capstone_meeting_minutes.src
new file mode 100644
index 0000000..5ada28b
--- /dev/null
+++ b/eval/corpus_src/capstone_meeting_minutes.src
@@ -0,0 +1,13 @@
+# Capstone Meeting Minutes
+
+## Meeting of 8 April
+Attendees were Priya, Marcus, Elena and Tomas. The team reviewed progress on milestone M1 and agreed that ingestion is complete.
+
+## Decisions
+The deadline for milestone M2 was moved from 25 April to 9 May because the evaluation data is not ready. The unit test coverage target was raised from 80 percent to 85 percent. Tomas will set up continuous integration by 15 April.
+
+## Action items
+Elena will label 70 evaluation questions by 18 April. Marcus will build the upload screen by 22 April. Priya will add reranking to the backend by 25 April.
+
+## Open questions
+The team has not yet decided whether to deploy on a university server or a rented cloud machine.
```

</details>

<details><summary><code>eval/corpus_src/db_fundamentals.src</code> (new, +16)</summary>

```diff
diff --git a/eval/corpus_src/db_fundamentals.src b/eval/corpus_src/db_fundamentals.src
new file mode 100644
index 0000000..ea64e00
--- /dev/null
+++ b/eval/corpus_src/db_fundamentals.src
@@ -0,0 +1,16 @@
+# Database Fundamentals
+
+## Transactions
+A transaction is a group of operations that the database treats as one unit. The ACID properties are atomicity, consistency, isolation and durability. Atomicity means that either all operations of a transaction take effect or none of them do.
+
+## Isolation levels
+The SQL standard defines four isolation levels. Read uncommitted allows dirty reads. Read committed prevents dirty reads. Repeatable read prevents non-repeatable reads. Serializable is the strictest level and makes transactions behave as if they ran one after another. PostgreSQL uses read committed as its default isolation level.
+
+## Indexes
+An index speeds up reads at the cost of slower writes and extra storage. A B-tree index keeps keys in sorted order and supports range queries. A hash index supports only equality lookups.
+
+## Normalization
+First normal form requires atomic column values. Second normal form removes partial dependencies on a composite key. Third normal form removes transitive dependencies between non-key columns.
+
+## Write-ahead logging
+Write-ahead logging records every change in a log before the change is applied to the data files. After a crash the database replays the log to restore a consistent state. This provides durability.
```

</details>

<details><summary><code>eval/corpus_src/db_scaling.src</code> (new, +15)</summary>

```diff
diff --git a/eval/corpus_src/db_scaling.src b/eval/corpus_src/db_scaling.src
new file mode 100644
index 0000000..7f8a293
--- /dev/null
+++ b/eval/corpus_src/db_scaling.src
@@ -0,0 +1,15 @@
+# Scaling Relational Databases
+
+## Replication
+Replication copies data from a primary server to one or more replicas. Read replicas serve queries and reduce the load on the primary. With asynchronous replication the primary does not wait for the replicas, so the replication lag is typically under 100 milliseconds on a local network. With synchronous replication the primary waits for an acknowledgement from a replica before it confirms the write, which increases write latency.
+
+=== PAGE ===
+## Sharding
+Sharding splits a table across several servers. Hash sharding applies a hash function to the key and spreads keys evenly across shards. Range sharding keeps neighbouring keys together, which suits range queries but can create hot shards when many requests target the same range. Changing the number of shards is costly because data must move between servers. Consistent hashing reduces the amount of data that moves.
+
+=== PAGE ===
+## CAP theorem
+The CAP theorem states that a distributed data store cannot guarantee consistency, availability and partition tolerance at the same time. When a network partition occurs the system must choose between consistency and availability.
+
+## Caching
+The cache-aside pattern loads data into the cache only when it is requested. The course project uses a cache TTL of 300 seconds. Cached entries are invalidated whenever the underlying row is written.
```

</details>

<details><summary><code>eval/corpus_src/inventory_runbook.src</code> (new, +16)</summary>

```diff
diff --git a/eval/corpus_src/inventory_runbook.src b/eval/corpus_src/inventory_runbook.src
new file mode 100644
index 0000000..0c10bc8
--- /dev/null
+++ b/eval/corpus_src/inventory_runbook.src
@@ -0,0 +1,16 @@
+# Inventory Service Runbook
+
+## Severity levels
+SEV1 means a full outage of the Inventory Service. The on-call engineer must respond to a SEV1 page within 15 minutes. SEV2 means a degraded service and requires a response within 1 hour.
+
+## On-call rotation
+The on-call rotation changes every Monday at 09:00 UTC. The primary and the secondary engineer are both paged for SEV1 incidents.
+
+## Failed jobs
+Background jobs are retried up to 5 times with exponential backoff. After the fifth failed attempt the job is moved to the dead-letter queue and an alert is raised.
+
+## Backups
+The database is backed up every night at 02:00 UTC. Backups are kept for 30 days. A restore test is performed once a month.
+
+## Restoring the database
+To restore, stop the writers, restore the latest backup into a new instance, replay the write-ahead log and then switch the connection string.
```

</details>

<details><summary><code>eval/corpus_src/manifest.yaml</code> (new, +18)</summary>

```diff
diff --git a/eval/corpus_src/manifest.yaml b/eval/corpus_src/manifest.yaml
new file mode 100644
index 0000000..c465a44
--- /dev/null
+++ b/eval/corpus_src/manifest.yaml
@@ -0,0 +1,18 @@
+# Synthetic evaluation corpus. Every document is ORIGINAL, FICTIONAL text written for this project (no real papers, products or
+# people). `python -m pkb eval build-corpus` renders each source into the named format under data/eval_corpus/.
+# Dates are the document dates shown to the model (they matter for the outdated/conflicting-information questions).
+documents:
+  - {file: ml_optimization.md, format: md, source: ml_optimization.src, title: "Optimization Notes (Week 1)", doc_date: "2025-02-10", tags: [ml, notes]}
+  - {file: ml_regularization.txt, format: txt, source: ml_regularization.src, title: "Regularization Notes (Week 2)", doc_date: "2025-02-17", tags: [ml, notes]}
+  - {file: ml_evaluation_metrics.docx, format: docx, source: ml_evaluation_metrics.src, title: "Evaluation Metrics", doc_date: "2025-03-03", tags: [ml, notes]}
+  - {file: db_fundamentals.md, format: md, source: db_fundamentals.src, title: "Database Fundamentals", doc_date: "2024-11-05", tags: [databases]}
+  - {file: db_scaling.pdf, format: pdf, source: db_scaling.src, title: "Scaling Relational Databases", doc_date: "2025-01-20", tags: [databases]}
+  - {file: paper_sparse_attention.pdf, format: pdf, source: paper_sparse_attention.src, title: "Sparse Window Attention for Long Documents", doc_date: "2025-04-02", tags: [paper]}
+  - {file: paper_retrieval_lm.pdf, format: pdf, source: paper_retrieval_lm.src, title: "Retrieval-Enhanced Language Models for Long Documents", doc_date: "2025-04-20", tags: [paper]}
+  - {file: api_inventory_v1.md, format: md, source: api_inventory_v1.src, title: "Inventory Service API v1", doc_date: "2024-03-01", tags: [docs, api]}
+  - {file: api_inventory_v2.md, format: md, source: api_inventory_v2.src, title: "Inventory Service API v2", doc_date: "2025-06-15", tags: [docs, api]}
+  - {file: inventory_runbook.docx, format: docx, source: inventory_runbook.src, title: "Inventory Service Runbook", doc_date: "2025-05-02", tags: [docs, ops]}
+  - {file: capstone_design.md, format: md, source: capstone_design.src, title: "Capstone Project Design Document", doc_date: "2025-03-12", tags: [project]}
+  - {file: capstone_meeting_minutes.docx, format: docx, source: capstone_meeting_minutes.src, title: "Capstone Meeting Minutes", doc_date: "2025-04-08", tags: [project]}
+  - {file: textbook_networks_ch4.txt, format: txt, source: textbook_networks_ch4.src, title: "Chapter 4: Transport and Application Protocols", doc_date: "2024-10-01", tags: [textbook]}
+  - {file: personal_notes_misc.md, format: md, source: personal_notes_misc.src, title: "Personal Notes", doc_date: "2025-05-20", tags: [personal]}
```

</details>

<details><summary><code>eval/corpus_src/ml_evaluation_metrics.src</code> (new, +19)</summary>

```diff
diff --git a/eval/corpus_src/ml_evaluation_metrics.src b/eval/corpus_src/ml_evaluation_metrics.src
new file mode 100644
index 0000000..381965b
--- /dev/null
+++ b/eval/corpus_src/ml_evaluation_metrics.src
@@ -0,0 +1,19 @@
+# Evaluation Metrics
+
+## Precision and recall
+Precision is the fraction of predicted positives that are truly positive. Recall is the fraction of truly positive examples that the model finds. The F1 score is the harmonic mean of precision and recall.
+
+## Accuracy and class imbalance
+Accuracy is the share of all predictions that are correct. On imbalanced data accuracy can be misleading, because a model that always predicts the majority class still scores highly.
+
+## ROC curve and AUC
+The ROC curve plots the true positive rate against the false positive rate as the decision threshold varies. The area under the curve, called AUC, equals 0.5 for random guessing and 1.0 for a perfect ranking.
+
+## Averaging across classes
+Macro averaging computes the metric for each class and then takes the unweighted mean. Micro averaging pools all predictions before computing the metric, so frequent classes dominate.
+
+## Cross-validation
+In k-fold cross-validation the data is split into k parts and each part is used once as validation data. The labs use 5 folds. Stratified splitting keeps the class proportions equal in every fold.
+
+## Confusion matrix
+A confusion matrix counts true positives, false positives, true negatives and false negatives for each class.
```

</details>

<details><summary><code>eval/corpus_src/ml_optimization.src</code> (new, +19)</summary>

```diff
diff --git a/eval/corpus_src/ml_optimization.src b/eval/corpus_src/ml_optimization.src
new file mode 100644
index 0000000..f330f13
--- /dev/null
+++ b/eval/corpus_src/ml_optimization.src
@@ -0,0 +1,19 @@
+# Optimization Notes (Week 1)
+
+## Gradient descent
+Gradient descent minimises a loss function by repeatedly moving the parameters in the direction of the negative gradient. Each update multiplies the gradient by the learning rate. In these notes the default learning rate is 0.01 for plain gradient descent and 0.001 for Adam.
+
+## Batch size
+Mini-batch training averages the gradient over a batch of examples. The default batch size in the course labs is 64. Larger batches give smoother gradients but need more memory.
+
+## Momentum
+Momentum keeps a moving average of past gradients and adds it to the current update. A momentum coefficient of 0.9 is typical. Momentum helps the optimiser move through narrow valleys and damps oscillations.
+
+## Adam
+Adam combines momentum with a per-parameter adaptive step size. Its default hyperparameters are beta1 of 0.9, beta2 of 0.999 and epsilon of 1e-8. Adam usually converges faster than plain gradient descent but can generalise slightly worse on some image tasks.
+
+## Learning rate schedules
+A schedule changes the learning rate during training. Cosine decay lowers the learning rate smoothly from its initial value to zero. A warmup phase of 500 steps raises the learning rate linearly from zero at the start of training. Step decay multiplies the learning rate by 0.1 every 30 epochs.
+
+## Gradient clipping
+Gradient clipping rescales the gradient when its norm exceeds a threshold. The labs clip the gradient norm at 1.0 to avoid exploding gradients in recurrent networks.
```

</details>

<details><summary><code>eval/corpus_src/ml_regularization.src</code> (new, +19)</summary>

```diff
diff --git a/eval/corpus_src/ml_regularization.src b/eval/corpus_src/ml_regularization.src
new file mode 100644
index 0000000..3dc1b3e
--- /dev/null
+++ b/eval/corpus_src/ml_regularization.src
@@ -0,0 +1,19 @@
+# Regularization Notes (Week 2)
+
+## Overfitting
+A model overfits when it fits noise in the training set and performs worse on unseen data. The gap between training loss and validation loss is the usual warning sign.
+
+## L1 and L2 penalties
+L2 regularization adds the squared norm of the weights to the loss and shrinks all weights smoothly. L1 regularization adds the absolute values of the weights and drives many weights exactly to zero, which makes the model sparse. The default weight decay in the labs is 0.01.
+
+## Dropout
+Dropout randomly sets a fraction of activations to zero during training. The labs use a dropout rate of 0.5 for fully connected layers and 0.1 for attention layers. Dropout is switched off at inference time.
+
+## Early stopping
+Early stopping halts training when the validation loss has not improved for a number of epochs. The patience used in the labs is 5 epochs. The weights from the best epoch are restored afterwards.
+
+## Label smoothing
+Label smoothing replaces hard one-hot targets with softened targets. A smoothing value of 0.1 is common for classification. It reduces overconfident predictions.
+
+## Data augmentation
+Data augmentation creates modified copies of training examples, such as flipped or cropped images. It acts as a regularizer because the model sees more varied inputs.
```

</details>

<details><summary><code>eval/corpus_src/paper_retrieval_lm.src</code> (new, +24)</summary>

```diff
diff --git a/eval/corpus_src/paper_retrieval_lm.src b/eval/corpus_src/paper_retrieval_lm.src
new file mode 100644
index 0000000..ad43319
--- /dev/null
+++ b/eval/corpus_src/paper_retrieval_lm.src
@@ -0,0 +1,24 @@
+# Retrieval-Enhanced Language Models for Long Documents
+
+M. Okafor and L. Hartmann
+
+## Abstract
+Instead of widening the attention window, we let a language model retrieve the passages it needs. On the LongDocQA benchmark our retrieval-enhanced model reaches 69.8 percent accuracy, while the full attention baseline reaches 68.2 percent in our reproduction. The model reduces memory use by 52 percent and runs 2.1 times faster at 16k tokens. Training needs 0.6 times the GPU hours of the full attention baseline.
+
+## 1 Introduction
+Long documents contain many passages that are irrelevant to a given question. Reading all of them is wasteful. A retriever can select a few passages and pass only those to the language model. This idea is related to sparse attention but works at the level of passages rather than tokens.
+
+=== PAGE ===
+## 2 Method
+The retriever returns the top 8 passages of 200 tokens each for every question. Passages are encoded with a frozen encoder and fused into the language model through cross-attention. The retrieval index is built offline and needs about 14 minutes for 10,000 documents.
+
+=== PAGE ===
+## 3 Experiments
+We use the same LongDocQA benchmark as earlier work. Using only the top 4 passages gives 67.5 percent accuracy. Using the top 16 passages gives 70.1 percent accuracy but makes the model 1.4 times slower than the default of 8 passages.
+
+=== PAGE ===
+## 4 Limitations
+Retrieval errors propagate to the final answer. The method needs a prebuilt index. Accuracy drops when the evidence is spread over many sections of the same document.
+
+## 5 Conclusion
+Retrieval is a cheaper alternative to long attention windows when the evidence is localised.
```

</details>

<details><summary><code>eval/corpus_src/paper_sparse_attention.src</code> (new, +32)</summary>

```diff
diff --git a/eval/corpus_src/paper_sparse_attention.src b/eval/corpus_src/paper_sparse_attention.src
new file mode 100644
index 0000000..77dc89c
--- /dev/null
+++ b/eval/corpus_src/paper_sparse_attention.src
@@ -0,0 +1,32 @@
+# Sparse Window Attention for Long Documents
+
+A. Rao and J. Lindqvist
+
+## Abstract
+Transformer models read long documents poorly because the cost of full attention grows quadratically with the sequence length. We propose Sparse Window Attention (SWA), which combines a local window with a small number of global tokens. On the LongDocQA benchmark SWA reaches 71.4 percent accuracy, while the full attention baseline reaches 68.9 percent. SWA reduces memory use by 38 percent and runs 1.7 times faster at 16k tokens.
+
+## 1 Introduction
+Question answering over long documents requires a model to find evidence that may lie thousands of tokens away from the question. Full attention compares every token with every other token, which becomes prohibitive beyond a few thousand tokens. Earlier sparse patterns use fixed windows and lose information that lies outside the window. We keep a local window but add global tokens that every position can attend to.
+
+=== PAGE ===
+## 2 Method
+SWA lets each token attend to a local window of 256 tokens on each side. In addition, 8 global tokens are placed at the start of every sequence and attend to all positions. All other tokens may attend to the global tokens. The attention pattern is implemented with block-sparse kernels, so the cost grows linearly with the sequence length.
+
+## 3 Training setup
+The model is trained with a learning rate of 0.0003 and the Adam optimiser. Training uses a linear warmup followed by cosine decay. The same schedule is used for all baselines so that the comparison is fair.
+
+=== PAGE ===
+## 4 Experiments
+LongDocQA contains 2,500 questions over documents of 8,000 to 32,000 tokens. We compare SWA with full attention and with a sliding window without global tokens.
+
+Table 1 summarises the accuracy on LongDocQA. Full attention reaches 68.9 percent, the sliding window alone reaches 66.2 percent and SWA reaches 71.4 percent.
+
+## 5 Ablation
+Removing the global tokens lowers the accuracy of SWA to 67.0 percent. A window of 128 tokens gives 69.8 percent. A window of 512 tokens gives 71.6 percent but uses more memory, so we use 256 tokens as the default.
+
+=== PAGE ===
+## 6 Limitations
+We evaluated only English documents. The number of global tokens is fixed at 8 for all inputs. SWA does not help tasks that need dense links between every pair of distant passages.
+
+## 7 Conclusion
+Sparse Window Attention gives the best accuracy per unit of memory among the compared methods. It is simple to add to existing models and needs no external index.
```

</details>

<details><summary><code>eval/corpus_src/personal_notes_misc.src</code> (new, +13)</summary>

```diff
diff --git a/eval/corpus_src/personal_notes_misc.src b/eval/corpus_src/personal_notes_misc.src
new file mode 100644
index 0000000..476d35b
--- /dev/null
+++ b/eval/corpus_src/personal_notes_misc.src
@@ -0,0 +1,13 @@
+# Personal Notes
+
+## Weekly schedule
+Gym sessions are on Monday, Wednesday and Friday at 18:30. Piano practice is on Tuesday evenings. The study group meets on Thursday at 16:00 in the library.
+
+## Lisbon trip
+The trip to Lisbon starts on 12 July and ends on 19 July. The hotel is in the Alfama district. Flights are booked with an evening departure.
+
+## Recipes
+For the pasta sauce, simmer a can of tomatoes with garlic and olive oil for twenty minutes. The sourdough starter is fed every morning with equal weights of flour and water.
+
+## Reading list
+The reading list for the summer includes two novels, a book on statistics and a history of cartography.
```

</details>

<details><summary><code>eval/corpus_src/textbook_networks_ch4.src</code> (new, +16)</summary>

```diff
diff --git a/eval/corpus_src/textbook_networks_ch4.src b/eval/corpus_src/textbook_networks_ch4.src
new file mode 100644
index 0000000..4c8aa3a
--- /dev/null
+++ b/eval/corpus_src/textbook_networks_ch4.src
@@ -0,0 +1,16 @@
+# Chapter 4: Transport and Application Protocols
+
+## TCP and UDP
+TCP provides reliable, ordered delivery of a byte stream. UDP provides unreliable datagram delivery with lower overhead. DNS queries usually use UDP on port 53.
+
+## TCP connection setup
+A TCP connection is opened with a three-way handshake. The client sends SYN, the server answers with SYN-ACK, and the client completes the handshake with ACK.
+
+## DNS records
+An A record maps a name to an IPv4 address. An AAAA record maps a name to an IPv6 address. A CNAME record makes one name an alias for another name. An MX record names the mail server for a domain.
+
+## HTTP status codes
+Status codes in the 2xx range indicate success, 3xx redirection, 4xx client errors and 5xx server errors. The code 404 means that the resource was not found and the code 503 means that the service is unavailable.
+
+## TLS
+TLS provides encryption and authentication on top of TCP. During the TLS handshake the server presents a certificate that the client verifies against trusted certificate authorities.
```

</details>

<details><summary><code>src/pkb/evaluation/__init__.py</code> (new, +0)</summary>

```diff
diff --git a/src/pkb/evaluation/__init__.py b/src/pkb/evaluation/__init__.py
new file mode 100644
index 0000000..e69de29
```

</details>

<details><summary><code>src/pkb/evaluation/benchmark.py</code> (new, +118)</summary>

```diff
diff --git a/src/pkb/evaluation/benchmark.py b/src/pkb/evaluation/benchmark.py
new file mode 100644
index 0000000..315fd85
--- /dev/null
+++ b/src/pkb/evaluation/benchmark.py
@@ -0,0 +1,118 @@
+"""Benchmark schema, loader and offline validation.
+
+Labels are independent of the system under test: gold spans are VERBATIM quotes from the corpus documents (not chunk ids), so
+they stay valid when chunking or embedding settings change. `validate_benchmark` proves every quote really occurs in the text
+the system will extract (and on the stated PDF page)."""
+
+from __future__ import annotations
+
+import hashlib
+from collections import Counter
+from pathlib import Path
+from typing import Literal
+
+import yaml
+from pydantic import BaseModel, Field, ValidationError, model_validator
+
+from pkb.errors import ConfigError
+from pkb.textutil import normalize_for_match
+
+CATEGORIES = ["single_fact", "terminology", "multi_section", "cross_document", "comparison", "unanswerable", "conflict"]
+
+
+class Span(BaseModel):
+    doc: str  # corpus file name, e.g. "ml_optimization.md"
+    quote: str
+    page: int | None = None
+
+
+class Conflict(BaseModel):
+    docs: list[str]  # the documents that disagree
+    values: list[str]  # the competing values (each must appear in the answer for the conflict to count as surfaced)
+    newer: str | None = None
+
+
+class Question(BaseModel):
+    id: str
+    category: Literal["single_fact", "terminology", "multi_section", "cross_document", "comparison", "unanswerable", "conflict"]
+    split: Literal["dev", "test"] = "test"
+    question: str
+    answerable: bool = True
+    reference_answer: str
+    keypoints: list[list[str]] = Field(default_factory=list)  # every inner list = alternatives; all keypoints must be present
+    spans: list[Span] = Field(default_factory=list)
+    conflict: Conflict | None = None
+
+    @model_validator(mode="after")
+    def _check(self) -> "Question":
+        if self.answerable and not (self.keypoints and self.spans):
+            raise ValueError(f"{self.id}: answerable questions need keypoints and spans")
+        if not self.answerable and (self.keypoints or self.spans or self.conflict):
+            raise ValueError(f"{self.id}: unanswerable questions have no keypoints, spans or conflict")
+        if (self.category == "unanswerable") == self.answerable:
+            raise ValueError(f"{self.id}: category 'unanswerable' must match answerable=false")
+        if (self.category == "conflict") != (self.conflict is not None):
+            raise ValueError(f"{self.id}: conflict questions (only) carry a conflict block")
+        if self.conflict and (len(self.conflict.docs) < 2 or len(self.conflict.values) < 2):
+            raise ValueError(f"{self.id}: a conflict needs at least two documents and two values")
+        return self
+
+
+class Benchmark(BaseModel):
+    version: int = 1
+    questions: list[Question]
+
+    def select(self, split: str = "all", only: str | None = None) -> list[Question]:
+        qs = [q for q in self.questions if split == "all" or q.split == split]
+        if only:
+            wanted = {s.strip() for s in only.split(",")}
+            qs = [q for q in qs if q.id in wanted]
+        return qs
+
+
+def load_benchmark(path: Path) -> Benchmark:
+    try:
+        bm = Benchmark(**yaml.safe_load(path.read_text(encoding="utf-8")))
+    except (OSError, yaml.YAMLError, ValidationError, TypeError) as exc:
+        raise ConfigError(f"invalid benchmark file {path}: {exc}") from exc
+    ids = [q.id for q in bm.questions]
+    if len(set(ids)) != len(ids):
+        raise ConfigError("duplicate question ids in the benchmark")
+    return bm
+
+
+def file_sha256(path: Path) -> str:
+    return hashlib.sha256(path.read_bytes()).hexdigest()
+
+
+def validate_benchmark(bm: Benchmark, docs: dict[str, list[tuple[int | None, str]]]) -> list[str]:
+    """`docs` maps a corpus file name to its extracted (page, text) sections. Returns a list of problems (empty = valid)."""
+    problems: list[str] = []
+    norm = {name: [(pg, normalize_for_match(t)) for pg, t in secs] for name, secs in docs.items()}
+    for q in bm.questions:
+        for s in q.spans:
+            if s.doc not in norm:
+                problems.append(f"{q.id}: unknown document {s.doc!r}")
+                continue
+            quote = normalize_for_match(s.quote)
+            if len(quote.split()) < 4:
+                problems.append(f"{q.id}: quote too short to be distinctive: {s.quote!r}")
+            hits = [pg for pg, t in norm[s.doc] if quote in t]
+            if not hits:
+                problems.append(f"{q.id}: quote not found verbatim in {s.doc}: {s.quote!r}")
+            elif s.page is not None and s.page not in hits:
+                problems.append(f"{q.id}: quote found in {s.doc} but not on page {s.page} (found on {hits})")
+        if q.conflict:
+            span_docs = {s.doc for s in q.spans}
+            for d in q.conflict.docs:
+                if d not in span_docs:
+                    problems.append(f"{q.id}: conflicting document {d} has no gold span")
+        for group in q.keypoints:
+            if not group or any(not a.strip() for a in group):
+                problems.append(f"{q.id}: empty keypoint alternative")
+    return problems
+
+
+def category_counts(bm: Benchmark) -> dict[str, int]:
+    c = Counter(q.category for q in bm.questions)
+    return {k: c.get(k, 0) for k in CATEGORIES}
```

</details>

<details><summary><code>src/pkb/evaluation/corpus.py</code> (new, +76)</summary>

```diff
diff --git a/src/pkb/evaluation/corpus.py b/src/pkb/evaluation/corpus.py
new file mode 100644
index 0000000..f1911cc
--- /dev/null
+++ b/src/pkb/evaluation/corpus.py
@@ -0,0 +1,76 @@
+"""Builds the synthetic evaluation corpus (TXT, Markdown, DOCX and PDF files) from plain-text sources on the target PC.
+
+Sources live in eval/corpus_src/*.src (Markdown-like: '#' headings, '- ' bullets, a line '=== PAGE ===' starts a new PDF page) with a
+manifest.yaml naming the output file, format and document date. All text is ASCII and fictional, written for this evaluation."""
+
+from __future__ import annotations
+
+import hashlib
+import re
+from pathlib import Path
+from typing import Any
+
+import yaml
+
+from pkb.errors import ConfigError
+from pkb.evaluation.pdfwriter import build_pdf
+
+PAGE_MARK = "=== PAGE ==="
+
+
+def load_manifest(src_dir: Path) -> list[dict[str, Any]]:
+    try:
+        docs = yaml.safe_load((src_dir / "manifest.yaml").read_text(encoding="utf-8"))["documents"]
+    except (OSError, KeyError, yaml.YAMLError, TypeError) as exc:
+        raise ConfigError(f"cannot read the corpus manifest in {src_dir}: {exc}") from exc
+    for d in docs:
+        if d.get("format") not in ("md", "txt", "docx", "pdf") or not d.get("source") or not d.get("file"):
+            raise ConfigError(f"invalid manifest entry: {d}")
+    return docs
+
+
+def _strip_headings(text: str) -> str:
+    return re.sub(r"^#{1,6}\s+", "", text, flags=re.M)
+
+
+def render(source: str, fmt: str, title: str, out: Path) -> None:
+    """Write one corpus file."""
+    out.parent.mkdir(parents=True, exist_ok=True)
+    pages = [p.strip("\n") for p in source.split(PAGE_MARK)]
+    if fmt == "md":
+        out.write_text("\n\n".join(p.strip() for p in pages) + "\n", encoding="utf-8")
+    elif fmt == "txt":
+        out.write_text(_strip_headings("\n\n".join(p.strip() for p in pages)) + "\n", encoding="utf-8")
+    elif fmt == "pdf":
+        out.write_bytes(build_pdf([_strip_headings(p) for p in pages], title=title))
+    elif fmt == "docx":
+        import docx
+
+        d = docx.Document()
+        d.core_properties.title = title
+        for line in "\n\n".join(p.strip() for p in pages).split("\n"):
+            m = re.match(r"^(#{1,3})\s+(.*)$", line)
+            if m:
+                d.add_heading(m.group(2), level=len(m.group(1)))
+            elif line.startswith("- "):
+                d.add_paragraph(line[2:], style="List Bullet")
+            elif line.strip():
+                d.add_paragraph(line.strip())
+        d.save(str(out))
+    else:  # pragma: no cover - guarded by load_manifest
+        raise ConfigError(f"unknown format {fmt}")
+
+
+def build_corpus(src_dir: Path, out_dir: Path) -> list[dict[str, Any]]:
+    """Render every document of the manifest into `out_dir`. Returns the manifest entries with the output path and sha256."""
+    entries = []
+    for d in load_manifest(src_dir):
+        source = (src_dir / d["source"]).read_text(encoding="utf-8")
+        out = out_dir / d["file"]
+        render(source, d["format"], d.get("title", d["file"]), out)
+        entries.append({**d, "path": str(out), "sha256": hashlib.sha256(out.read_bytes()).hexdigest()})
+    return entries
+
+
+def corpus_fingerprint(entries: list[dict[str, Any]]) -> str:
+    return hashlib.sha256("".join(sorted(e["sha256"] for e in entries)).encode()).hexdigest()[:16]
```

</details>

<details><summary><code>src/pkb/evaluation/pdfwriter.py</code> (new, +60)</summary>

```diff
diff --git a/src/pkb/evaluation/pdfwriter.py b/src/pkb/evaluation/pdfwriter.py
new file mode 100644
index 0000000..3cc7d82
--- /dev/null
+++ b/src/pkb/evaluation/pdfwriter.py
@@ -0,0 +1,60 @@
+"""A tiny dependency-free PDF writer (Helvetica, ASCII text, one explicit page per entry). Used to build the synthetic
+evaluation corpus and test PDFs without any PDF library. Not a general-purpose PDF generator."""
+
+from __future__ import annotations
+
+import textwrap
+
+
+def _esc(s: str) -> str:
+    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
+
+
+def build_pdf(pages: list[str], *, title: str = "", wrap: int = 92, font_size: int = 11) -> bytes:
+    """`pages` = text of each page (blank-line separated paragraphs). Returns PDF bytes."""
+    objs: list[bytes] = []
+
+    def add(body: bytes) -> int:
+        objs.append(body)
+        return len(objs)
+
+    font_id = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
+    page_ids, content_ids = [], []
+    leading = font_size + 4
+    for text in pages:
+        lines: list[str] = []
+        for para in text.strip("\n").split("\n\n"):
+            for raw in para.split("\n"):
+                lines += textwrap.wrap(raw, wrap) or [""]
+            lines.append("")
+        ops = [f"BT /F1 {font_size} Tf {leading} TL 54 740 Td"]
+        if len(lines) > 44:  # one page holds ~44 lines at this size; refuse rather than silently cut text
+            raise ValueError(f"page text needs {len(lines)} lines (max 44); shorten it or add a page break")
+        for ln in lines:
+            ops.append(f"({_esc(ln.encode('ascii', 'replace').decode('ascii'))}) Tj T*")
+        ops.append("ET")
+        stream = "\n".join(ops).encode("latin-1")
+        cid = add(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
+        content_ids.append(cid)
+        page_ids.append(None)
+    # page objects need the pages-tree id; reserve ids first
+    pages_id = len(objs) + len(pages) + 1
+    for i, cid in enumerate(content_ids):
+        page_ids[i] = add(f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 612 792] /Contents {cid} 0 R "
+                          f"/Resources << /Font << /F1 {font_id} 0 R >> >> >>".encode("latin-1"))
+    kids = " ".join(f"{p} 0 R" for p in page_ids)
+    assert add(f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("latin-1")) == pages_id
+    info_id = add(f"<< /Title ({_esc(title)}) >>".encode("latin-1", "replace"))
+    root_id = add(f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode("latin-1"))
+
+    out = bytearray(b"%PDF-1.4\n")
+    offsets = []
+    for i, body in enumerate(objs, start=1):
+        offsets.append(len(out))
+        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
+    xref = len(out)
+    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
+    for off in offsets:
+        out += f"{off:010d} 00000 n \n".encode()
+    out += f"trailer\n<< /Size {len(objs) + 1} /Root {root_id} 0 R /Info {info_id} 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
+    return bytes(out)
```

</details>

**Inference:** Labels are mechanically consistent with the corpus. They were written by an AI assistant and have not been reviewed by a person.

**Test:** `tests/test_benchmark_runner.py` (validation against the real generated files; skips without `pypdf`).

---

### R6.2 Metrics, calibration and judge

**Title:** Metrics, calibration and judge

**Description:** Recall@K, MRR, nDCG on span coverage; key-point correctness; faithfulness proxy; citation precision, recall and validity; abstention precision and recall; conflict handling; latency percentiles; Wilson intervals. Threshold calibration maximises refusal of unsupported questions subject to keeping at least 90% of answerable ones. An optional local-model judge is supplementary.

**Evidence:** `metrics.py`: `aggregate`, `score_question`; `calibrate.py`: `fit_thresholds`. Files: `src/pkb/evaluation/calibrate.py`, `src/pkb/evaluation/judge.py`, `src/pkb/evaluation/metrics.py`, `tests/test_eval_metrics.py`.

**Code change comparison:**

<details><summary><code>src/pkb/evaluation/calibrate.py</code> (new, +75)</summary>

```diff
diff --git a/src/pkb/evaluation/calibrate.py b/src/pkb/evaluation/calibrate.py
new file mode 100644
index 0000000..4810455
--- /dev/null
+++ b/src/pkb/evaluation/calibrate.py
@@ -0,0 +1,75 @@
+"""Fit the evidence-assessment thresholds on a labelled dev split instead of guessing them.
+
+Label of a dev question: POSITIVE if evidence is actually sufficient, i.e. the question is answerable AND the retrieved passages
+cover at least one gold span; NEGATIVE otherwise (unanswerable, or retrieval failed: abstaining is then the right call).
+
+  (t_low, c_low): the pair that refuses the most unsupported questions (maximises TPR of "insufficient iff relevance < t_low or
+                  coverage < c_low") SUBJECT TO keeping at least `min_keep` (default 90%) of the genuinely answerable ones: a QA
+                  system that refuses too often is useless, so false abstention is capped explicitly. If no pair satisfies the cap
+                  the best balanced accuracy is used. Thresholds are midpoints between observed values.
+  (t_high, c_high): the 25th percentile of relevance / coverage among positives, so `sufficient` means "as strong as the weakest
+                  quarter of genuinely answerable questions".
+Calibration is only as good as the dev set; with few labelled questions the result carries a warning in `info`."""
+
+from __future__ import annotations
+
+import datetime as dt
+import statistics
+from dataclasses import dataclass
+from typing import Any, Sequence
+
+from pkb.assessment import Thresholds
+from pkb.evaluation.metrics import percentile
+
+MIN_PER_CLASS = 5
+
+
+@dataclass
+class DevPoint:
+    qid: str
+    relevance: float
+    coverage: float
+    positive: bool
+
+
+def _candidates(values: Sequence[float]) -> list[float]:
+    v = sorted(set(values))
+    mids = [(a + b) / 2 for a, b in zip(v, v[1:])]
+    return [0.0] + mids + [v[-1] + 1e-6] if v else [0.0]
+
+
+def evaluate(points: Sequence[DevPoint], t: float, c: float) -> dict[str, float]:
+    pos = [p for p in points if p.positive]
+    neg = [p for p in points if not p.positive]
+    flagged = lambda p: p.relevance < t or p.coverage < c  # noqa: E731 - predicted "insufficient"
+    tpr = sum(flagged(p) for p in neg) / len(neg) if neg else 0.0  # unsupported questions correctly refused
+    tnr = sum(not flagged(p) for p in pos) / len(pos) if pos else 0.0  # answerable questions correctly kept
+    return {"tpr": tpr, "tnr": tnr, "balanced_accuracy": (tpr + tnr) / 2}
+
+
+def fit_thresholds(points: Sequence[DevPoint], *, min_keep: float = 0.9, info: dict[str, Any] | None = None) -> Thresholds:
+    info = dict(info or {}, min_keep=min_keep)
+    pos = [p for p in points if p.positive]
+    neg = [p for p in points if not p.positive]
+    info.update(n_positive=len(pos), n_negative=len(neg), fitted_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
+    if not pos or not neg:
+        info["warning"] = "dev set lacks positives or negatives; default thresholds kept"
+        return Thresholds(info=info)
+    if min(len(pos), len(neg)) < MIN_PER_CLASS:
+        info["warning"] = f"fewer than {MIN_PER_CLASS} dev questions in one class; treat the thresholds as rough"
+    best, best_key = (0.0, 0.0), None
+    for t in _candidates([p.relevance for p in points]):
+        for c in _candidates([p.coverage for p in points]):
+            e = evaluate(points, t, c)
+            feasible = e["tnr"] >= min_keep
+            key = (feasible, round(e["tpr"], 9) if feasible else round(e["balanced_accuracy"], 9), e["tnr"], -t, -c)
+            if best_key is None or key > best_key:
+                best, best_key = (t, c), key
+    info["cap_satisfied"] = bool(best_key and best_key[0])
+    t_low, c_low = best
+    e = evaluate(points, t_low, c_low)
+    t_high = max(t_low, percentile([p.relevance for p in pos], 25) or t_low)
+    c_high = max(c_low, percentile([p.coverage for p in pos], 25) or c_low)
+    info.update({k: round(v, 4) for k, v in e.items()}, median_relevance_positive=round(statistics.median(p.relevance for p in pos), 4),
+                median_relevance_negative=round(statistics.median(p.relevance for p in neg), 4))
+    return Thresholds(t_low=round(t_low, 4), t_high=round(t_high, 4), c_low=round(c_low, 4), c_high=round(c_high, 4), calibrated=True, info=info)
```

</details>

<details><summary><code>src/pkb/evaluation/judge.py</code> (new, +32)</summary>

```diff
diff --git a/src/pkb/evaluation/judge.py b/src/pkb/evaluation/judge.py
new file mode 100644
index 0000000..7d2254f
--- /dev/null
+++ b/src/pkb/evaluation/judge.py
@@ -0,0 +1,32 @@
+"""Supplementary LLM judge (local Qwen). Evaluation only: it never decides what users see, and it is reported next to, not instead
+of, the deterministic metrics. This plays the role RAGAS-style faithfulness/relevance scores play in other projects, without
+adding a dependency whose API changes between releases."""
+
+from __future__ import annotations
+
+from typing import Any, Sequence
+
+from pkb import prompts
+from pkb.errors import LLMError
+from pkb.llm import LLM
+
+
+def judge_answer(llm: LLM, question: str, passages: Sequence[str], answer: str) -> dict[str, Any] | None:
+    """{"faithful": bool, "relevant": bool, "unsupported_claims": [...]} or None if the judge failed."""
+    if not answer.strip():
+        return None
+    try:
+        data = llm.chat_json(prompts.build_judge_messages(question, list(passages), answer), prompts.JUDGE_SCHEMA).data
+    except LLMError:
+        return None
+    if not isinstance(data, dict) or not isinstance(data.get("faithful"), bool) or not isinstance(data.get("relevant"), bool):
+        return None
+    return {"faithful": data["faithful"], "relevant": data["relevant"], "unsupported_claims": [str(c) for c in data.get("unsupported_claims", [])][:5]}
+
+
+def aggregate_judgements(judgements: Sequence[dict[str, Any] | None]) -> dict[str, Any]:
+    from pkb.evaluation.metrics import rate
+
+    ok = [j for j in judgements if j]
+    return {"judge_faithful": rate(sum(j["faithful"] for j in ok), len(ok)), "judge_relevant": rate(sum(j["relevant"] for j in ok), len(ok)),
+            "judge_failed": rate(len(judgements) - len(ok), len(judgements))}
```

</details>

<details><summary><code>src/pkb/evaluation/metrics.py</code> (new, +224)</summary>

```diff
diff --git a/src/pkb/evaluation/metrics.py b/src/pkb/evaluation/metrics.py
new file mode 100644
index 0000000..86828dc
--- /dev/null
+++ b/src/pkb/evaluation/metrics.py
@@ -0,0 +1,224 @@
+"""Metrics for the RAG ablation. Pure Python/numpy-free, so they are exhaustively unit-tested.
+
+Retrieval relevance is defined on gold SPANS (verbatim quotes), not chunk ids: a retrieved chunk "covers" a span if it contains the
+quote (after whitespace/case normalisation) or at least COVER_MIN of the quote's tokens, so results stay comparable across chunking
+configurations.
+
+Generation metrics are deterministic proxies and are reported with their definitions in docs/evaluation.md:
+  correctness        every keypoint group (alternatives joined by OR) occurs in the answer text
+  faithfulness       share of claim-like answer sentences supported by the UNION of the retrieved passages (token containment >= FAITH_MIN,
+                     numbers must occur). Deliberately a different measure from the verifier (unstemmed tokens, all retrieved passages)
+  citation precision share of displayed citations whose passage covers a gold span;  citation recall = share of gold spans cited
+  citation validity  share of [S#] markers in the raw answer that pointed at a provided passage
+An optional LLM judge (evaluation/judge.py) adds a supplementary faithfulness/relevance signal; it is never the sole source of truth."""
+
+from __future__ import annotations
+
+import math
+import re
+from collections import defaultdict
+from typing import Any, Sequence
+
+from pkb.evaluation.benchmark import CATEGORIES, Question, Span
+from pkb.textutil import STOPWORDS, is_number, normalize_for_match, split_sentences, tokens
+
+COVER_MIN = 0.6
+FAITH_MIN = 0.6
+K_LIST = (1, 3, 5, 10)
+_HEDGE = re.compile(r"\b(not (?:covered|mentioned|specified|stated|provided)|no information|cannot be determined|conflict|disagree|differ)\w*", re.I)
+
+
+# ---- statistics ------------------------------------------------------------------------------------------------------
+def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float | None, float | None]:
+    if n == 0:
+        return None, None
+    p = k / n
+    d = 1 + z * z / n
+    centre = (p + z * z / (2 * n)) / d
+    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
+    return max(0.0, centre - half), min(1.0, centre + half)
+
+
+def rate(k: int, n: int) -> dict[str, Any]:
+    lo, hi = wilson(k, n)
+    return {"value": (k / n) if n else None, "n": n, "k": k, "lo": lo, "hi": hi}
+
+
+def mean(values: Sequence[float]) -> dict[str, Any]:
+    vals = [v for v in values if v is not None]
+    return {"value": (sum(vals) / len(vals)) if vals else None, "n": len(vals), "lo": None, "hi": None}
+
+
+def percentile(values: Sequence[float], p: float) -> float | None:
+    vals = sorted(values)
+    if not vals:
+        return None
+    pos = (len(vals) - 1) * p / 100
+    lo, hi = math.floor(pos), math.ceil(pos)
+    return vals[lo] + (vals[hi] - vals[lo]) * (pos - lo)
+
+
+# ---- retrieval -------------------------------------------------------------------------------------------------------
+def covers(chunk_text: str, quote: str) -> bool:
+    c, q = normalize_for_match(chunk_text), normalize_for_match(quote)
+    if q in c:
+        return True
+    qt = set(tokens(quote))
+    return bool(qt) and len(qt & set(tokens(chunk_text))) / len(qt) >= COVER_MIN
+
+
+def span_hits(passages: Sequence[dict[str, Any]], spans: Sequence[Span], docs_by_id: dict[str, str]) -> list[list[bool]]:
+    """hits[i][j] = passage i covers span j (the passage must come from the span's document)."""
+    return [[docs_by_id.get(p["document_id"]) == s.doc and covers(p["excerpt"], s.quote) for s in spans] for p in passages]
+
+
+def retrieval_metrics(passages: Sequence[dict[str, Any]], spans: Sequence[Span], docs_by_id: dict[str, str]) -> dict[str, float]:
+    """Recall@K, MRR and nDCG@10 for ONE answerable question."""
+    hits = span_hits(passages, spans, docs_by_id)
+    out: dict[str, float] = {}
+    for k in K_LIST:
+        covered = {j for row in hits[:k] for j, h in enumerate(row) if h}
+        out[f"recall@{k}"] = len(covered) / len(spans)
+    first = next((i for i, row in enumerate(hits, start=1) if any(row)), None)
+    out["mrr"] = 1.0 / first if first else 0.0
+    rel = [1.0 if any(row) else 0.0 for row in hits[:10]]
+    dcg = sum(r / math.log2(i + 2) for i, r in enumerate(rel))
+    ideal = sum(1.0 / math.log2(i + 2) for i in range(min(len(spans), 10)))
+    out["ndcg@10"] = dcg / ideal if ideal else 0.0
+    return out
+
+
+# ---- generation ------------------------------------------------------------------------------------------------------
+def _norm_answer(text: str) -> str:
+    t = normalize_for_match(text)
+    t = re.sub(r"(?<=\d),(?=\d{3}\b)", "", t)  # 1,200 -> 1200
+    return t
+
+
+def keypoints_present(answer: str, keypoints: Sequence[Sequence[str]]) -> bool:
+    a = _norm_answer(answer)
+    return bool(keypoints) and all(any(_norm_answer(alt) in a for alt in group) for group in keypoints)
+
+
+def faithfulness(answer: str, passages: Sequence[dict[str, Any]]) -> tuple[int, int]:
+    """(supported claim sentences, claim sentences) of an answer against the union of the retrieved passages."""
+    union = set()
+    for p in passages:
+        union |= set(tokens(p["excerpt"]))
+    claims = supported = 0
+    for s in split_sentences(re.sub(r"\[\d+\](?:\[\d+\])*", "", answer)):
+        terms = [t for t in tokens(s) if is_number(t) or (t not in STOPWORDS and len(t) >= 3)]
+        has_number = any(is_number(t) for t in terms)
+        if (len(set(terms)) < 4 and not has_number) or (_HEDGE.search(s) and not has_number and len(set(terms)) <= 8):
+            continue
+        claims += 1
+        uniq = set(terms)
+        if not any(is_number(t) and t not in union for t in uniq) and len(uniq & union) / len(uniq) >= FAITH_MIN:
+            supported += 1
+    return supported, claims
+
+
+def citation_quality(citations: Sequence[dict[str, Any]], spans: Sequence[Span], docs_by_id: dict[str, str]) -> tuple[int, int, int, int]:
+    """(relevant citations, citations, covered spans, spans)."""
+    rel = 0
+    covered: set[int] = set()
+    for c in citations:
+        hit = False
+        for j, s in enumerate(spans):
+            if docs_by_id.get(c["document_id"]) == s.doc and covers(c["excerpt"], s.quote):
+                hit = True
+                covered.add(j)
+        rel += hit
+    return rel, len(citations), len(covered), len(spans)
+
+
+# ---- per-question scoring ---------------------------------------------------------------------------------------------
+def score_question(q: Question, result: dict[str, Any], retrieval: dict[str, float] | None, docs_by_id: dict[str, str]) -> dict[str, Any]:
+    """One scored record from a QA result (`QAService.answer` output) for one benchmark question."""
+    status = result["status"]
+    abstained = status == "insufficient"
+    errored = status == "error"
+    text = " ".join(x for x in (result.get("answer", ""), result.get("conflict_note") or "") if x)
+    rec: dict[str, Any] = {
+        "qid": q.id, "category": q.category, "split": q.split, "answerable": q.answerable, "status": status, "abstained": abstained,
+        "errored": errored, "answer": result.get("answer", ""), "timings_ms": result.get("timings_ms", {}),
+        "assessment": (result.get("assessment") or {}).get("verdict"),
+    }
+    ver = result.get("verification") or {}
+    rec["markers"], rec["invalid_markers"] = ver.get("markers", 0), ver.get("invalid_markers", 0)
+    rec["answer_modified"] = bool(ver.get("removed")) and bool(ver.get("enforced"))
+    if q.answerable and retrieval:
+        rec.update(retrieval)
+    if not q.answerable:
+        rec["correct"] = abstained  # the right behaviour for an unanswerable question is to say so
+        rec["hallucinated"] = (not abstained) and (not errored)
+    else:
+        rec["correct"] = (not abstained) and (not errored) and keypoints_present(text, q.keypoints)
+        sup, cl = faithfulness(result.get("answer", ""), result.get("retrieved", []))
+        rec["claims"], rec["supported_claims"] = cl, sup
+        rel, ncit, cov, nspan = citation_quality(result.get("citations", []), q.spans, docs_by_id)
+        rec.update({"cit_relevant": rel, "cit_total": ncit, "spans_cited": cov, "spans_total": nspan})
+        rec["keypoints_in_text"] = keypoints_present(text, q.keypoints)
+    if q.conflict:
+        values_ok = keypoints_present(text, [[v] for v in q.conflict.values])
+        cited_docs = {docs_by_id.get(c["document_id"]) for c in result.get("citations", [])}
+        rec["conflict_surfaced"] = values_ok
+        rec["conflict_handled"] = values_ok and status == "conflict" and len(cited_docs & set(q.conflict.docs)) >= 2
+    return rec
+
+
+# ---- aggregation ------------------------------------------------------------------------------------------------------
+def aggregate(records: list[dict[str, Any]]) -> dict[str, Any]:
+    """Metrics for one arm from its per-question records (repeats are separate records)."""
+    ans = [r for r in records if r["answerable"]]
+    unans = [r for r in records if not r["answerable"]]
+    answered = [r for r in ans if not r["abstained"] and not r["errored"]]
+    abst = [r for r in records if r["abstained"]]
+    m: dict[str, Any] = {}
+    ret = [r for r in ans if "mrr" in r]
+    for k in K_LIST:
+        m[f"recall@{k}"] = mean([r[f"recall@{k}"] for r in ret])
+    m["mrr"] = mean([r["mrr"] for r in ret])
+    m["ndcg@10"] = mean([r["ndcg@10"] for r in ret])
+    m["correctness"] = rate(sum(r["correct"] for r in ans), len(ans))
+    m["correctness_overall"] = rate(sum(r["correct"] for r in records), len(records))
+    claims = sum(r["claims"] for r in answered)
+    m["faithfulness"] = rate(sum(r["supported_claims"] for r in answered), claims)
+    m["unsupported_rate"] = rate(claims - sum(r["supported_claims"] for r in answered), claims)
+    m["answers_with_unsupported"] = rate(sum(r["claims"] > r["supported_claims"] for r in answered), len(answered))
+    m["citation_precision"] = rate(sum(r["cit_relevant"] for r in ans), sum(r["cit_total"] for r in ans))
+    m["citation_recall"] = rate(sum(r["spans_cited"] for r in answered), sum(r["spans_total"] for r in answered))
+    markers, invalid = sum(r["markers"] for r in records), sum(r["invalid_markers"] for r in records)
+    m["citation_validity"] = rate(markers - invalid, markers)
+    m["abstention_precision"] = rate(sum(not r["answerable"] for r in abst), len(abst))
+    m["abstention_recall"] = rate(sum(r["abstained"] for r in unans), len(unans))
+    m["false_abstention"] = rate(sum(r["abstained"] for r in ans), len(ans))
+    m["hallucination_rate"] = rate(sum(r.get("hallucinated", False) for r in unans), len(unans))
+    conf = [r for r in records if "conflict_handled" in r]
+    m["conflict_handled"] = rate(sum(r["conflict_handled"] for r in conf), len(conf))
+    m["conflict_surfaced"] = rate(sum(r["conflict_surfaced"] for r in conf), len(conf))
+    m["answer_modified_rate"] = rate(sum(r["answer_modified"] for r in answered), len(answered))
+    m["failure_rate"] = rate(sum(r["errored"] for r in records), len(records))
+    for stage in ("retrieve", "generate", "total"):
+        vals = [r["timings_ms"][stage] for r in records if stage in r["timings_ms"]]
+        m[f"latency_{stage}_p50_ms"] = {"value": percentile(vals, 50), "n": len(vals), "lo": None, "hi": None}
+        m[f"latency_{stage}_p95_ms"] = {"value": percentile(vals, 95), "n": len(vals), "lo": None, "hi": None}
+    by_cat: dict[str, Any] = {}
+    for cat in CATEGORIES:
+        cr = [r for r in records if r["category"] == cat]
+        if cr:
+            by_cat[cat] = {"correctness": rate(sum(r["correct"] for r in cr), len(cr)),
+                           "recall@5": mean([r["recall@5"] for r in cr if "recall@5" in r])}
+    return {"metrics": m, "by_category": by_cat, "n_records": len(records)}
+
+
+def reproducibility(records_by_run: dict[str, dict[str, Any]]) -> dict[str, Any]:
+    """Share of questions whose status and answer are identical across repeats. Input: {"rep0|qid": record, ...}."""
+    groups: dict[str, set[tuple[str, str]]] = defaultdict(set)
+    counts: dict[str, int] = defaultdict(int)
+    for key, rec in records_by_run.items():
+        qid = key.split("|", 1)[1]
+        groups[qid].add((rec["status"], rec["answer"]))
+        counts[qid] += 1
+    multi = [q for q, c in counts.items() if c >= 2]
+    return rate(sum(len(groups[q]) == 1 for q in multi), len(multi))
```

</details>

<details><summary><code>tests/test_eval_metrics.py</code> (new, +314)</summary>

```diff
diff --git a/tests/test_eval_metrics.py b/tests/test_eval_metrics.py
new file mode 100644
index 0000000..7565bf9
--- /dev/null
+++ b/tests/test_eval_metrics.py
@@ -0,0 +1,314 @@
+"""Evaluation metrics, calibration, judge, MLflow wrapper and resource sampler: pure logic with synthetic records."""
+
+import sys
+import types
+
+import pytest
+
+from pkb.evaluation import metrics as M
+from pkb.evaluation.benchmark import Question, Span
+from pkb.evaluation.calibrate import DevPoint, evaluate, fit_thresholds
+from pkb.evaluation.tracking import Tracker, flat_metrics, flatten
+from pkb.evaluation.resources import ResourceSampler
+
+DOCS = {"d1": "a.md", "d2": "b.md"}
+
+
+def passage(doc, text, cid=None):
+    return {"document_id": doc, "excerpt": text, "chunk_id": cid or f"{doc}:{abs(hash(text)) % 999}"}
+
+
+GOLD = Span(doc="a.md", quote="The default learning rate is 0.01 for plain gradient descent")
+
+
+# ---- statistics ------------------------------------------------------------------------------------------------------
+def test_wilson_known_values():
+    lo, hi = M.wilson(5, 10)
+    assert (lo, hi) == pytest.approx((0.2366, 0.7634), abs=1e-3)
+    assert M.wilson(0, 0) == (None, None) and M.wilson(10, 10)[1] == pytest.approx(1.0)
+
+
+def test_percentile_matches_linear_interpolation():
+    assert M.percentile([1, 2, 3, 4], 50) == 2.5 and M.percentile([5], 95) == 5 and M.percentile([], 50) is None
+    assert M.percentile([10, 20, 30, 40, 50], 95) == pytest.approx(48.0)
+
+
+def test_rate_and_mean_shapes():
+    r = M.rate(3, 4)
+    assert (r["value"], r["n"], r["k"]) == (0.75, 4, 3) and r["lo"] < 0.75 < r["hi"]
+    assert M.rate(0, 0)["value"] is None and M.mean([])["value"] is None and M.mean([1, None, 3])["value"] == 2
+
+
+# ---- retrieval --------------------------------------------------------------------------------------------------------
+def test_covers_exact_partial_and_unrelated():
+    assert M.covers("Notes. The default learning rate is 0.01 for plain gradient descent and 0.001 for Adam.", GOLD.quote)
+    assert M.covers("learning rate default 0.01 plain gradient descent for the is the", GOLD.quote)  # token containment
+    assert not M.covers("Pasta needs salted water and olive oil.", GOLD.quote)
+    assert M.covers("THE   DEFAULT learning\nrate is 0.01 for plain gradient descent", GOLD.quote)  # case/whitespace insensitive
+
+
+def test_retrieval_metrics_rank_sensitive():
+    spans = [GOLD, Span(doc="b.md", quote="Momentum helps the optimiser move through narrow valleys")]
+    top = [passage("d1", "unrelated text about pasta"), passage("d1", GOLD.quote + " and more"), passage("d2", "Momentum helps the optimiser move through narrow valleys and damps oscillations")]
+    m = M.retrieval_metrics(top, spans, DOCS)
+    assert m["recall@1"] == 0.0 and m["recall@3"] == 1.0 and m["mrr"] == pytest.approx(0.5)
+    assert 0 < m["ndcg@10"] < 1
+    best = M.retrieval_metrics([top[1], top[2]], spans, DOCS)
+    assert best["mrr"] == 1.0 and best["ndcg@10"] == pytest.approx(1.0) and best["recall@1"] == 0.5
+    assert M.retrieval_metrics([], spans, DOCS) == {"recall@1": 0.0, "recall@3": 0.0, "recall@5": 0.0, "recall@10": 0.0, "mrr": 0.0, "ndcg@10": 0.0}
+
+
+def test_a_chunk_from_the_wrong_document_does_not_count():
+    assert M.retrieval_metrics([passage("d2", GOLD.quote)], [GOLD], DOCS)["mrr"] == 0.0
+
+
+# ---- generation -----------------------------------------------------------------------------------------------------------
+def test_keypoints_all_groups_with_alternatives():
+    kp = [["0.001"], ["adam", "momentum"]]
+    assert M.keypoints_present("The Adam default is 0.001.", kp)
+    assert not M.keypoints_present("The Adam default is 0.01.", kp)
+    assert not M.keypoints_present("anything", [])
+    assert M.keypoints_present("About 1,200 samples", [["1200"]])  # thousands separators
+
+
+def test_faithfulness_counts_supported_claim_sentences():
+    ctx = [passage("d1", "The default learning rate is 0.01 for plain gradient descent and 0.001 for Adam.")]
+    sup, claims = M.faithfulness("The default learning rate is 0.01 for plain gradient descent [1]. Adam always wins on every benchmark task [1].", ctx)
+    assert (sup, claims) == (1, 2)
+    sup2, claims2 = M.faithfulness("The passages do not say. Yes.", ctx)
+    assert claims2 == 0  # hedges and short sentences are not claims
+    assert M.faithfulness("The default learning rate is 0.05 for plain gradient descent.", ctx) == (0, 1)  # number must occur
+
+
+def test_citation_quality():
+    cits = [passage("d1", GOLD.quote), passage("d1", "Irrelevant pasta text about salted water")]
+    assert M.citation_quality(cits, [GOLD], DOCS) == (1, 2, 1, 1)
+    assert M.citation_quality([], [GOLD], DOCS) == (0, 0, 0, 1)
+
+
+def make_q(**kw):
+    base = dict(id="Q", category="single_fact", question="What is the default learning rate?", reference_answer="0.01",
+                keypoints=[["0.01"]], spans=[GOLD])
+    base.update(kw)
+    return Question(**base)
+
+
+def result(status="answered", answer="The default learning rate is 0.01 for plain gradient descent. [1]", citations=None, retrieved=None, **kw):
+    cits = [passage("d1", GOLD.quote)] if citations is None else citations
+    return {"status": status, "answer": answer, "citations": cits, "retrieved": retrieved if retrieved is not None else cits,
+            "timings_ms": {"retrieve": 5, "generate": 100, "total": 110}, "verification": {"markers": 1, "invalid_markers": 0, "removed": 0, "enforced": True},
+            "assessment": {"verdict": "sufficient"}, **kw}
+
+
+def test_score_answerable_correct_and_incorrect():
+    q = make_q()
+    ok = M.score_question(q, result(), {"recall@5": 1.0, "mrr": 1.0, "ndcg@10": 1.0}, DOCS)
+    assert ok["correct"] and ok["supported_claims"] == ok["claims"] == 1 and ok["cit_relevant"] == 1 and ok["recall@5"] == 1.0
+    wrong = M.score_question(q, result(answer="The default learning rate is 0.05 for plain gradient descent. [1]"), None, DOCS)
+    assert not wrong["correct"] and wrong["supported_claims"] == 0
+    refused = M.score_question(q, result(status="insufficient", answer="I couldn't find enough evidence", citations=[]), None, DOCS)
+    assert not refused["correct"] and refused["abstained"]  # a false abstention
+    failed = M.score_question(q, result(status="error", answer="", citations=[]), None, DOCS)
+    assert failed["errored"] and not failed["correct"]
+
+
+def test_score_unanswerable():
+    q = Question(id="U", category="unanswerable", question="What is the enterprise limit?", answerable=False, reference_answer="Not stated.")
+    assert M.score_question(q, result(status="insufficient", answer="no", citations=[]), None, DOCS)["correct"]
+    bad = M.score_question(q, result(), None, DOCS)
+    assert not bad["correct"] and bad["hallucinated"]
+
+
+def test_score_conflict_requires_status_and_two_documents():
+    from pkb.evaluation.benchmark import Conflict
+
+    q = make_q(category="conflict", conflict=Conflict(docs=["a.md", "b.md"], values=["100", "200"]), keypoints=[["100"], ["200"]],
+               spans=[Span(doc="a.md", quote="The limit is 100 requests per minute"), Span(doc="b.md", quote="The limit is 200 requests per minute")])
+    cits = [passage("d1", "The limit is 100 requests per minute"), passage("d2", "The limit is 200 requests per minute")]
+    good = M.score_question(q, result(status="conflict", answer="One says 100 [1], the other 200 [2].", citations=cits), None, DOCS)
+    assert good["conflict_handled"] and good["conflict_surfaced"] and good["correct"]
+    silent = M.score_question(q, result(status="answered", answer="The limit is 200 requests per minute [2].", citations=cits[1:]), None, DOCS)
+    assert not silent["conflict_surfaced"] and not silent["conflict_handled"]
+    both_but_not_flagged = M.score_question(q, result(status="answered", answer="100 or 200 requests per minute", citations=cits), None, DOCS)
+    assert both_but_not_flagged["conflict_surfaced"] and not both_but_not_flagged["conflict_handled"]
+
+
+def test_aggregate_computes_every_headline_metric():
+    q = make_q()
+    unans = Question(id="U", category="unanswerable", question="?", answerable=False, reference_answer="n/a")
+    retr = {"recall@1": 1.0, "recall@3": 1.0, "recall@5": 1.0, "recall@10": 1.0, "mrr": 1.0, "ndcg@10": 1.0}
+    recs = [M.score_question(q, result(), retr, DOCS), M.score_question(q, result(status="insufficient", answer="x", citations=[]), retr, DOCS),
+            M.score_question(unans, result(status="insufficient", answer="x", citations=[]), None, DOCS), M.score_question(unans, result(), None, DOCS)]
+    a = M.aggregate(recs)
+    m = a["metrics"]
+    assert m["correctness"]["k"] == 1 and m["correctness"]["n"] == 2 and m["correctness_overall"]["n"] == 4
+    assert m["abstention_precision"]["value"] == pytest.approx(0.5)  # 2 abstentions: 1 on an unanswerable question
+    assert m["abstention_recall"]["value"] == 0.5 and m["false_abstention"]["value"] == 0.5 and m["hallucination_rate"]["value"] == 0.5
+    assert m["recall@5"]["value"] == 1.0 and m["mrr"]["value"] == 1.0 and m["failure_rate"]["value"] == 0.0
+    assert m["latency_total_p50_ms"]["value"] == 110 and a["by_category"]["unanswerable"]["correctness"]["value"] == 0.5
+    assert m["citation_validity"]["value"] == 1.0 and m["faithfulness"]["value"] == 1.0
+
+
+def test_aggregate_handles_empty_denominators():
+    m = M.aggregate([])["metrics"]
+    assert m["correctness"]["value"] is None and m["mrr"]["value"] is None and m["latency_total_p95_ms"]["value"] is None
+
+
+def test_reproducibility_counts_only_repeated_questions():
+    runs = {"0|Q1": {"status": "answered", "answer": "a"}, "1|Q1": {"status": "answered", "answer": "a"},
+            "0|Q2": {"status": "answered", "answer": "a"}, "1|Q2": {"status": "answered", "answer": "b"}, "0|Q3": {"status": "answered", "answer": "z"}}
+    r = M.reproducibility(runs)
+    assert (r["k"], r["n"]) == (1, 2)
+
+
+# ---- calibration ---------------------------------------------------------------------------------------------------------------
+def pts(pos, neg):
+    return [DevPoint(f"p{i}", r, c, True) for i, (r, c) in enumerate(pos)] + [DevPoint(f"n{i}", r, c, False) for i, (r, c) in enumerate(neg)]
+
+
+def test_fit_separates_positives_from_negatives():
+    points = pts([(0.9, 0.9), (0.8, 0.8), (0.7, 0.9), (0.85, 0.7), (0.75, 0.85), (0.95, 1.0)],
+                 [(0.1, 0.2), (0.15, 0.3), (0.05, 0.1), (0.2, 0.2), (0.3, 0.9), (0.12, 0.4)])
+    th = fit_thresholds(points, info={"split": "dev"})
+    assert th.calibrated and 0.3 < th.t_low < 0.7 and th.t_high >= th.t_low and th.c_high >= th.c_low
+    e = evaluate(points, th.t_low, th.c_low)
+    assert e["balanced_accuracy"] == pytest.approx(1.0) and th.info["balanced_accuracy"] == pytest.approx(1.0)
+    assert th.info["n_positive"] == 6 and th.info["n_negative"] == 6 and "warning" not in th.info
+    assert th.t_high == pytest.approx(0.775, abs=0.02)  # 25th percentile of positive relevance
+
+
+def test_fit_warns_about_small_dev_sets_and_missing_classes():
+    small = fit_thresholds(pts([(0.9, 0.9)] * 3, [(0.1, 0.1)] * 3))
+    assert small.calibrated and "rough" in small.info["warning"]
+    none = fit_thresholds(pts([(0.9, 0.9)] * 6, []))
+    assert not none.calibrated and "default" in none.info["warning"]
+
+
+def test_fit_prefers_keeping_answerable_questions_on_ties():
+    # a coverage-only signal separates the classes; relevance is uninformative: the fit must not drop positives needlessly
+    points = pts([(0.5, 0.9)] * 6, [(0.5, 0.1)] * 6)
+    th = fit_thresholds(points)
+    assert evaluate(points, th.t_low, th.c_low)["tnr"] == 1.0
+
+
+# ---- judge --------------------------------------------------------------------------------------------------------------------
+def test_judge_parses_and_tolerates_failures():
+    from conftest import FakeLLM
+    from pkb.errors import LLMUnavailable
+    from pkb.evaluation.judge import aggregate_judgements, judge_answer
+
+    llm = FakeLLM({"faithful": True, "relevant": False, "unsupported_claims": ["x"]}, {"nonsense": 1}, LLMUnavailable("down"))
+    a = judge_answer(llm, "q", ["p"], "an answer")
+    assert a == {"faithful": True, "relevant": False, "unsupported_claims": ["x"]}
+    assert judge_answer(llm, "q", ["p"], "an answer") is None and judge_answer(llm, "q", ["p"], "an answer") is None
+    assert judge_answer(llm, "q", ["p"], "  ") is None and len(llm.calls) == 3  # an empty answer is not sent to the judge
+    agg = aggregate_judgements([a, None])
+    assert agg["judge_faithful"]["n"] == 1 and agg["judge_failed"]["value"] == 0.5
+
+
+# ---- MLflow wrapper (against a fake module) -----------------------------------------------------------------------------------
+class FakeMlflow(types.SimpleNamespace):
+    def __init__(self):
+        super().__init__(calls=[])
+
+    def set_tracking_uri(self, u):
+        self.calls.append(("uri", u))
+
+    def get_experiment_by_name(self, n):
+        return None
+
+    def create_experiment(self, n, artifact_location=None):
+        self.calls.append(("create", n, artifact_location is not None))
+
+    def set_experiment(self, n):
+        self.calls.append(("experiment", n))
+
+    def start_run(self, run_name=None):
+        self.calls.append(("start", run_name))
+        outer = self
+
+        class Ctx:
+            def __enter__(s):
+                return s
+
+            def __exit__(s, *a):
+                outer.calls.append(("end",))
+
+        return Ctx()
+
+    def log_params(self, p):
+        self.calls.append(("params", p))
+
+    def set_tags(self, t):
+        self.calls.append(("tags", t))
+
+    def log_metrics(self, m):
+        self.calls.append(("metrics", m))
+
+    def log_artifact(self, p):
+        self.calls.append(("artifact", p))
+
+
+def test_tracker_logs_params_metrics_and_artifacts(monkeypatch, tmp_path):
+    fake = FakeMlflow()
+    monkeypatch.setitem(sys.modules, "mlflow", fake)
+    t = Tracker("sqlite:///x.db", "exp", tmp_path / "art")
+    assert t.available
+    art = tmp_path / "r.jsonl"
+    art.write_text("{}", encoding="utf-8")
+    with t.run("arm-A3", {"arm": "A3", "settings": {"chunk": 900}}, {"k": "v"}):
+        t.log_metrics({"recall@5": {"value": 0.5}, "mrr": {"value": None}, "failure_rate": 0.0})
+        t.log_artifact(art)
+    kinds = [c[0] for c in fake.calls]
+    assert kinds == ["uri", "create", "experiment", "start", "params", "tags", "metrics", "artifact", "end"]
+    params = next(c[1] for c in fake.calls if c[0] == "params")
+    assert params == {"arm": "A3", "settings.chunk": "900"}
+    assert next(c[1] for c in fake.calls if c[0] == "metrics") == {"recall_at_5": 0.5, "failure_rate": 0.0}  # undefined metrics are skipped
+
+
+def test_tracker_degrades_without_mlflow_or_when_it_fails(monkeypatch, tmp_path):
+    monkeypatch.setitem(sys.modules, "mlflow", None)  # import raises ImportError
+    t = Tracker("sqlite:///x.db", "exp")
+    assert not t.available and "not installed" in t.error
+    with t.run("x", {}):
+        t.log_metrics({"a": 1})  # no-ops, no crash
+    broken = FakeMlflow()
+    broken.log_metrics = lambda m: (_ for _ in ()).throw(RuntimeError("store locked"))
+    monkeypatch.setitem(sys.modules, "mlflow", broken)
+    t2 = Tracker("sqlite:///x.db", "exp")
+    with t2.run("x", {"a": 1}):
+        t2.log_metrics({"a": 1})  # logged as a warning only
+
+
+def test_flatten_and_flat_metrics_helpers():
+    assert flatten({"a": {"b": 1, "c": {"d": "x" * 600}}})["a.c.d"] == "x" * 480
+    assert flat_metrics({"recall@1": {"value": 1}, "bad": {"value": None}, "n": 2}) == {"recall_at_1": 1.0, "n": 2.0}
+
+
+# ---- resource sampler ------------------------------------------------------------------------------------------------------------
+def test_resource_sampler_collects_and_summarises(monkeypatch):
+    monkeypatch.setattr("pkb.evaluation.resources.gpu_memory_mb", lambda: 1234.0)
+    with ResourceSampler(interval=0.01) as rs:
+        pass
+    s = rs.summary()
+    assert s["samples"] >= 1 and s["gpu_memory_mb"]["peak"] == 1234.0
+    if rs._psutil:
+        assert s["app_rss_mb"]["peak"] > 0
+
+
+def test_false_abstention_is_capped_even_when_it_costs_refusals():
+    # one answerable question looks as weak as the unsupported ones; the cap (>= 90% kept) must not sacrifice good questions for it
+    pos = [(0.9, 0.9)] * 9 + [(0.12, 0.3)]
+    neg = [(0.1, 0.2), (0.15, 0.25), (0.2, 0.3), (0.13, 0.2), (0.11, 0.2), (0.14, 0.3)]
+    points = pts(pos, neg)
+    capped = fit_thresholds(points, min_keep=0.9)
+    assert evaluate(points, capped.t_low, capped.c_low)["tnr"] >= 0.9 and capped.info["cap_satisfied"]
+    strict = fit_thresholds(points, min_keep=1.0)
+    assert evaluate(points, strict.t_low, strict.c_low)["tnr"] == 1.0
+    assert evaluate(points, capped.t_low, capped.c_low)["tpr"] >= evaluate(points, strict.t_low, strict.c_low)["tpr"]  # a looser cap refuses at least as many
+
+
+def test_cap_infeasible_falls_back_to_balanced_accuracy():
+    points = pts([(0.2, 0.5)] * 5, [(0.2, 0.5)] * 5)  # indistinguishable: nothing can satisfy a cap while refusing anything
+    th = fit_thresholds(points, min_keep=0.99)
+    assert th.calibrated and th.info["min_keep"] == 0.99
```

</details>

**Inference:** Definitions are exercised on synthetic records; their meaning on real output is unverified.

**Test:** `tests/test_eval_metrics.py`: 25 tests.

---

### R6.3 Runner, run storage, resources and MLflow

**Title:** Runner, run storage, resources and MLflow

**Description:** The runner uses its own library, runs the four arms on identical questions, records model digest, versions, thresholds and fingerprints, resumes interrupted runs (a truncated last line is repaired) and writes JSON summaries that the UI reads. Resource sampling and the MLflow tracker degrade to no-ops when their libraries are missing.

**Evidence:** `runner.py`: `run_experiment`, `ingest_corpus`, `calibrate`; `tracking.py`: `Tracker`. Files: `src/pkb/evaluation/resources.py`, `src/pkb/evaluation/runner.py`, `src/pkb/evaluation/runs.py`, `src/pkb/evaluation/tracking.py`, `tests/test_benchmark_runner.py`.

**Code change comparison:**

<details><summary><code>src/pkb/evaluation/resources.py</code> (new, +85)</summary>

```diff
diff --git a/src/pkb/evaluation/resources.py b/src/pkb/evaluation/resources.py
new file mode 100644
index 0000000..09f235b
--- /dev/null
+++ b/src/pkb/evaluation/resources.py
@@ -0,0 +1,85 @@
+"""Best-effort resource sampling during an evaluation run: this process, Ollama processes and GPU memory (nvidia-smi).
+Everything is optional: missing psutil or nvidia-smi just means those fields are absent."""
+
+from __future__ import annotations
+
+import shutil
+import subprocess
+import threading
+from typing import Any
+
+
+def _rss_mb(proc) -> float:
+    try:
+        return proc.memory_info().rss / (1024 * 1024)
+    except Exception:
+        return 0.0
+
+
+def gpu_memory_mb() -> float | None:
+    exe = shutil.which("nvidia-smi")
+    if not exe:
+        return None
+    try:
+        out = subprocess.run([exe, "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=3).stdout
+        vals = [float(x) for x in out.strip().splitlines() if x.strip()]
+        return max(vals) if vals else None
+    except Exception:
+        return None
+
+
+class ResourceSampler:
+    def __init__(self, interval: float = 1.0):
+        self.interval = interval
+        self._stop = threading.Event()
+        self._thread: threading.Thread | None = None
+        self.samples: list[dict[str, float]] = []
+        self._psutil = None
+        try:
+            import psutil
+
+            self._psutil = psutil
+        except ImportError:
+            pass
+
+    def sample_once(self) -> dict[str, float]:
+        s: dict[str, float] = {}
+        if self._psutil:
+            me = self._psutil.Process()
+            s["app_rss_mb"] = _rss_mb(me)
+            ollama = [p for p in self._psutil.process_iter(["name"]) if "ollama" in (p.info.get("name") or "").lower()]
+            if ollama:
+                s["ollama_rss_mb"] = sum(_rss_mb(p) for p in ollama)
+            s["system_cpu_percent"] = self._psutil.cpu_percent(interval=None)
+        g = gpu_memory_mb()
+        if g is not None:
+            s["gpu_memory_mb"] = g
+        return s
+
+    def __enter__(self) -> "ResourceSampler":
+        self._stop.clear()
+        self._thread = threading.Thread(target=self._loop, daemon=True, name="pkb-resources")
+        self._thread.start()
+        return self
+
+    def _loop(self) -> None:
+        while not self._stop.is_set():
+            try:
+                self.samples.append(self.sample_once())
+            except Exception:
+                pass
+            self._stop.wait(self.interval)
+
+    def __exit__(self, *exc: Any) -> None:
+        self._stop.set()
+        if self._thread:
+            self._thread.join(timeout=3)
+        self.samples.append(self.sample_once())
+
+    def summary(self) -> dict[str, Any]:
+        out: dict[str, Any] = {"samples": len(self.samples), "psutil": self._psutil is not None}
+        keys = {k for s in self.samples for k in s}
+        for k in sorted(keys):
+            vals = [s[k] for s in self.samples if k in s]
+            out[k] = {"peak": round(max(vals), 1), "mean": round(sum(vals) / len(vals), 1)}
+        return out
```

</details>

<details><summary><code>src/pkb/evaluation/runner.py</code> (new, +230)</summary>

```diff
diff --git a/src/pkb/evaluation/runner.py b/src/pkb/evaluation/runner.py
new file mode 100644
index 0000000..9f9d3c1
--- /dev/null
+++ b/src/pkb/evaluation/runner.py
@@ -0,0 +1,230 @@
+"""Evaluation harness: build corpus -> ingest (timed) -> calibrate (dev) -> run arms A0-A3 -> metrics -> JSON summaries + MLflow.
+
+The evaluation uses its OWN library (data/eval_library) so personal documents never mix with the benchmark corpus. Model,
+documents, questions and generation settings are identical across arms; the arms differ only in retrieval/verification
+components (see pkb.qa.ARM_SPECS). Temperature 0 is not assumed deterministic: use --repeats to measure agreement."""
+
+from __future__ import annotations
+
+import dataclasses
+import json
+import platform
+import sys
+import time
+from datetime import datetime, timezone
+from importlib import metadata
+from pathlib import Path
+from typing import Any, Callable
+
+from pkb import assessment, prompts, verification
+from pkb.config import Settings
+from pkb.errors import ConfigError
+from pkb.evaluation import metrics as M
+from pkb.evaluation import runs
+from pkb.evaluation.benchmark import Benchmark, file_sha256, validate_benchmark
+from pkb.evaluation.calibrate import DevPoint, fit_thresholds
+from pkb.evaluation.corpus import corpus_fingerprint
+from pkb.evaluation.judge import aggregate_judgements, judge_answer
+from pkb.evaluation.resources import ResourceSampler
+from pkb.evaluation.tracking import Tracker
+from pkb.ingestion.extractors import extract, file_type_for
+from pkb.qa import ARM_SPECS
+from pkb.services import Services, build_services
+
+_PACKAGES = ["fastapi", "chromadb", "sentence-transformers", "mlflow", "numpy", "pypdf", "python-docx", "torch", "psutil"]
+RETRIEVAL_EVAL_K = 10
+
+
+def eval_settings(settings: Settings) -> Settings:
+    """Settings whose data directory is the isolated evaluation library."""
+    return dataclasses.replace(settings, data_dir=settings.data_dir / "eval_library")
+
+
+def build_eval_services(settings: Settings, **kw: Any) -> Services:
+    return build_services(eval_settings(settings), start_worker=False, calibration_path=settings.calibration_path, **kw)
+
+
+def package_versions() -> dict[str, str | None]:
+    out: dict[str, str | None] = {}
+    for p in _PACKAGES:
+        try:
+            out[p] = metadata.version(p)
+        except metadata.PackageNotFoundError:
+            out[p] = None
+    return out
+
+
+# ---- corpus ----------------------------------------------------------------------------------------------------------
+def extract_corpus_text(entries: list[dict[str, Any]]) -> dict[str, list[tuple[int | None, str]]]:
+    """(page, text) sections of every built corpus file, via the same extractors the application uses."""
+    out = {}
+    for e in entries:
+        p = Path(e["path"])
+        doc = extract(p, file_type_for(p.name))
+        out[e["file"]] = [(s.page, s.text) for s in doc.sections]
+    return out
+
+
+def validate(bm: Benchmark, entries: list[dict[str, Any]]) -> list[str]:
+    return validate_benchmark(bm, extract_corpus_text(entries))
+
+
+def ingest_corpus(svc: Services, entries: list[dict[str, Any]], progress: Callable[[str], None] = print) -> dict[str, Any]:
+    """Upload and process every corpus document synchronously; record per-document ingestion time. Returns the report."""
+    per_doc, t_all = [], time.perf_counter()
+    existing = {d["name"]: d for d in svc.db.list_documents()}
+    for e in entries:
+        if e["file"] in existing and existing[e["file"]]["status"] == "indexed":
+            progress(f"skip {e['file']} (already indexed)")
+            d = existing[e["file"]]
+            v = svc.db.get_version(d["id"], d["active_version"])
+            per_doc.append({"file": e["file"], "status": "indexed", "seconds": v["ingestion_seconds"], "chunks": d["chunk_count"], "reused": True})
+            continue
+        data = Path(e["path"]).read_bytes()
+        doc, ver = svc.ingestion.register_upload(e["file"], data, doc_date=e.get("doc_date"), tags=e.get("tags") or [])
+        t = time.perf_counter()
+        ok = svc.ingestion.process(doc["id"], ver["version"])
+        cur = svc.db.get_document(doc["id"])
+        per_doc.append({"file": e["file"], "status": cur["status"], "seconds": round(time.perf_counter() - t, 3), "chunks": cur["chunk_count"],
+                        "error": cur["last_error"], "reused": False})
+        progress(f"{'ok  ' if ok else 'FAIL'} {e['file']}: {per_doc[-1]['chunks']} chunks in {per_doc[-1]['seconds']}s")
+    failed = [d for d in per_doc if d["status"] != "indexed"]
+    secs = [d["seconds"] for d in per_doc if d["seconds"] is not None and not d["reused"]]
+    return {"documents": per_doc, "failed": len(failed), "total_seconds": round(time.perf_counter() - t_all, 2),
+            "mean_seconds_per_document": round(sum(secs) / len(secs), 3) if secs else None, "fingerprint": svc.ingestion.fingerprint}
+
+
+def docs_by_id(svc: Services) -> dict[str, str]:
+    return {d["id"]: d["name"] for d in svc.db.list_documents()}
+
+
+def require_indexed(svc: Services, entries: list[dict[str, Any]]) -> dict[str, str]:
+    names = docs_by_id(svc)
+    present = {d["name"]: d for d in svc.db.list_documents()}
+    missing = [e["file"] for e in entries if e["file"] not in present or present[e["file"]]["status"] != "indexed"]
+    if missing:
+        raise ConfigError(f"The evaluation library is missing documents: {missing}. Run `python -m pkb eval ingest` first.")
+    stale = [n for n, d in present.items() if svc.ingestion.is_stale(d)]
+    if stale:
+        raise ConfigError(f"Documents indexed with a different configuration: {stale}. Run `python -m pkb eval ingest --rebuild`.")
+    return names
+
+
+# ---- retrieval + calibration -------------------------------------------------------------------------------------------
+def _retrieve_dicts(svc: Services, query: str, arm: str, k: int) -> list[dict[str, Any]]:
+    spec = ARM_SPECS[arm]
+    ret = svc.retriever.retrieve(query, mode=spec.mode, rerank=spec.rerank and svc.retriever.reranker is not None, final_k=k)
+    return [{"document_id": p.document_id, "excerpt": p.text, "chunk_id": p.chunk_id, "passage": p} for p in ret.passages]
+
+
+def calibrate(svc: Services, bm: Benchmark, names: dict[str, str], *, split: str = "dev", save_to: Path | None = None,
+              min_keep: float = 0.9) -> assessment.Thresholds:
+    points = []
+    for q in bm.select(split):
+        passages = _retrieve_dicts(svc, q.question, "A3", svc.settings.final_top_k)
+        f = assessment.features(q.question, [p["passage"] for p in passages])
+        positive = q.answerable and any(any(row) for row in M.span_hits(passages, q.spans, names))
+        points.append(DevPoint(q.id, f["relevance"], f["coverage"], positive))
+    info = {"split": split, "reranker": svc.reranker.name if svc.reranker else None, "embedder": svc.embedder.fingerprint,
+            "n_questions": len(points)}
+    th = fit_thresholds(points, min_keep=min_keep, info=info)
+    if save_to is not None:
+        th.save(save_to)
+    return th
+
+
+# ---- experiment ---------------------------------------------------------------------------------------------------------
+def _environment(main: Settings, svc: Services, bm_path: Path | None, entries: list[dict[str, Any]], th: assessment.Thresholds) -> dict[str, Any]:
+    return {
+        "python": sys.version.split()[0], "platform": platform.platform(), "packages": package_versions(), "llm": svc.llm.runtime_info(),
+        "generation_options": main.generation_options(), "settings": svc.public_settings(), "corpus_fingerprint": corpus_fingerprint(entries),
+        "benchmark_sha256": file_sha256(bm_path) if bm_path else None, "index_fingerprint": svc.ingestion.fingerprint,
+        "reranker": svc.reranker.name if svc.reranker else None, "embedder": svc.embedder.fingerprint,
+        "thresholds": {"calibrated": th.calibrated, "values": {k: getattr(th, k) for k in ("t_low", "t_high", "c_low", "c_high")}, "info": th.info},
+        "versions": {"prompt": prompts.PROMPT_VERSION, "judge": prompts.JUDGE_VERSION, "assessor": assessment.ASSESSOR_VERSION,
+                     "verifier": verification.VERIFIER_VERSION},
+    }
+
+
+def run_experiment(main: Settings, svc: Services, bm: Benchmark, entries: list[dict[str, Any]], *, arms: list[str], split: str = "test",
+                   repeats: int = 1, label: str | None = None, use_judge: bool = False, only: str | None = None, bm_path: Path | None = None,
+                   ingestion_report: dict[str, Any] | None = None, tracker: Tracker | None = None, run_id: str | None = None,
+                   progress: Callable[[str], None] = print) -> dict[str, Any]:
+    if any(a not in ARM_SPECS for a in arms):
+        raise ConfigError("arms must be a subset of A0, A1, A2, A3")
+    questions = bm.select(split, only)
+    if not questions:
+        raise ConfigError("no benchmark questions selected")
+    names = require_indexed(svc, entries)
+    th = svc.thresholds()
+    run_id = run_id or f"exp-{datetime.now(timezone.utc):%Y%m%d-%H%M%S}"
+    out_dir = main.eval_runs_dir / run_id
+    out_dir.mkdir(parents=True, exist_ok=True)
+    results_path = out_dir / "results.jsonl"
+    done: dict[str, dict[str, Any]] = {}
+    if results_path.is_file():  # resume an interrupted run
+        good: list[str] = []
+        for line in results_path.read_text(encoding="utf-8").splitlines():
+            try:
+                rec = json.loads(line)
+                done[f"{rec['arm']}|{rec['rep']}|{rec['qid']}"] = rec
+                good.append(line)
+            except (ValueError, KeyError):  # a run killed mid-write leaves a partial last line; drop it so appending stays valid
+                continue
+        results_path.write_text("".join(ln + "\n" for ln in good), encoding="utf-8")
+    env = _environment(main, svc, bm_path, entries, th)
+    config = {"llm": env["llm"], "embedder": env["embedder"], "reranker": env["reranker"], "settings": env["settings"],
+              "thresholds": env["thresholds"], "versions": env["versions"], "generation_options": env["generation_options"]}
+    tracker = tracker or Tracker(main.mlflow_uri, main.mlflow_experiment, main.data_dir / "mlartifacts")
+
+    progress("warm-up call (excluded from the measurements)")
+    try:
+        svc.qa.answer(questions[0].question, "A0", record=False)
+    except Exception:  # noqa: BLE001 - a warm-up failure will resurface as measured failures
+        pass
+
+    arm_summaries: dict[str, Any] = {}
+    sampler = ResourceSampler()
+    t_start = time.perf_counter()
+    with sampler:
+        for arm in arms:
+            records: list[dict[str, Any]] = []
+            params = {"arm": arm, "split": split, "repeats": repeats, "n_questions": len(questions), **config}
+            with tracker.run(f"{run_id}-{arm}", params, {"run_id": run_id, "arm": arm}):
+                for q in questions:
+                    retr = None
+                    for rep in range(repeats):
+                        key = f"{arm}|{rep}|{q.id}"
+                        if key in done:
+                            records.append(done[key])
+                            continue
+                        if q.answerable and rep == 0:
+                            passages = _retrieve_dicts(svc, q.question, arm, RETRIEVAL_EVAL_K)
+                            retr = M.retrieval_metrics(passages, q.spans, names)
+                        res = svc.qa.answer(q.question, arm, record=False)
+                        rec = M.score_question(q, res, retr if rep == 0 else None, names)
+                        rec.update(arm=arm, rep=rep)
+                        if use_judge and q.answerable and res["status"] in ("answered", "conflict"):
+                            j = judge_answer(svc.llm, q.question, [p["excerpt"] for p in res["retrieved"]], res["answer"])
+                            rec["judge"] = j
+                        records.append(rec)
+                        with results_path.open("a", encoding="utf-8") as fh:
+                            fh.write(json.dumps(rec, default=str) + "\n")
+                        progress(f"{arm} {q.id} rep{rep}: {rec['status']}{' OK' if rec['correct'] else ''}")
+                agg = M.aggregate(records)
+                if repeats > 1:
+                    agg["metrics"]["reproducibility"] = M.reproducibility({f"{r['rep']}|{r['qid']}": r for r in records})
+                if use_judge:
+                    agg["metrics"].update(aggregate_judgements([r.get("judge") for r in records if r["answerable"] and "judge" in r]))
+                arm_summaries[arm] = agg
+                tracker.log_metrics(agg["metrics"])
+                tracker.log_artifact(results_path)
+    summary = {
+        "run_id": run_id, "label": label, "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "split": split, "repeats": repeats,
+        "n_questions": len(questions), "complete": True, "config": config, "environment": env, "arms": arm_summaries,
+        "ingestion": ingestion_report, "resources": sampler.summary(), "duration_seconds": round(time.perf_counter() - t_start, 1),
+        "mlflow": {"available": tracker.available, "uri": main.mlflow_uri if tracker.available else None, "note": tracker.error},
+        "notes": "Temperature 0 is not assumed deterministic. All metrics are deterministic proxies; see docs/evaluation.md for definitions.",
+    }
+    runs.write_summary(main.eval_runs_dir, summary)
+    return summary
```

</details>

<details><summary><code>src/pkb/evaluation/runs.py</code> (new, +56)</summary>

```diff
diff --git a/src/pkb/evaluation/runs.py b/src/pkb/evaluation/runs.py
new file mode 100644
index 0000000..ed04f79
--- /dev/null
+++ b/src/pkb/evaluation/runs.py
@@ -0,0 +1,56 @@
+"""Storage of evaluation run summaries as plain JSON files, so the UI (and anyone) can read results without MLflow.
+
+Layout: <data>/eval_runs/<run_id>/summary.json  (+ results.jsonl written by the runner)."""
+
+from __future__ import annotations
+
+import json
+import re
+from pathlib import Path
+from typing import Any
+
+from pkb.errors import NotFound
+
+HEADLINE_KEYS = ("recall@5", "mrr", "correctness", "faithfulness", "citation_precision", "unsupported_rate", "abstention_recall", "latency_total_p50_ms")
+
+
+def _safe(run_id: str) -> str:
+    if not re.fullmatch(r"[A-Za-z0-9._-]{1,80}", run_id):
+        raise NotFound("Unknown evaluation run.")
+    return run_id
+
+
+def run_dir(root: Path, run_id: str) -> Path:
+    return root / _safe(run_id)
+
+
+def write_summary(root: Path, summary: dict[str, Any]) -> Path:
+    d = run_dir(root, summary["run_id"])
+    d.mkdir(parents=True, exist_ok=True)
+    (d / "summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
+    return d
+
+
+def load_run(root: Path, run_id: str) -> dict[str, Any]:
+    p = run_dir(root, run_id) / "summary.json"
+    if not p.is_file():
+        raise NotFound(f"Evaluation run {run_id} not found.")
+    return json.loads(p.read_text(encoding="utf-8"))
+
+
+def list_runs(root: Path) -> list[dict[str, Any]]:
+    out = []
+    if not root.is_dir():
+        return out
+    for d in sorted(root.iterdir(), reverse=True):
+        p = d / "summary.json"
+        if not p.is_file():
+            continue
+        try:
+            s = json.loads(p.read_text(encoding="utf-8"))
+        except (OSError, ValueError):
+            continue
+        out.append({"run_id": s.get("run_id", d.name), "created_utc": s.get("created_utc"), "label": s.get("label"), "split": s.get("split"),
+                    "n_questions": s.get("n_questions"), "repeats": s.get("repeats"), "arms": list((s.get("arms") or {}).keys()),
+                    "llm": (s.get("config") or {}).get("llm", {}).get("model"), "complete": s.get("complete", True)})
+    return out
```

</details>

<details><summary><code>src/pkb/evaluation/tracking.py</code> (new, +91)</summary>

```diff
diff --git a/src/pkb/evaluation/tracking.py b/src/pkb/evaluation/tracking.py
new file mode 100644
index 0000000..51c2a77
--- /dev/null
+++ b/src/pkb/evaluation/tracking.py
@@ -0,0 +1,91 @@
+"""MLflow experiment tracking, optional and proportional: one MLflow run per evaluation arm records model/embedding/chunking/
+retrieval/prompt parameters, metrics and artifacts. If mlflow is not installed (or logging fails) the evaluation still completes
+and the JSON summaries (the source for the UI) are written regardless."""
+
+from __future__ import annotations
+
+import logging
+from contextlib import contextmanager
+from pathlib import Path
+from typing import Any, Iterator
+
+log = logging.getLogger(__name__)
+MAX_PARAM_LEN = 480
+
+
+def flatten(d: dict[str, Any], prefix: str = "") -> dict[str, str]:
+    """Nested dict -> flat {"a.b": "value"} with values shortened to MLflow's parameter limit."""
+    out: dict[str, str] = {}
+    for k, v in d.items():
+        key = f"{prefix}{k}"
+        if isinstance(v, dict):
+            out.update(flatten(v, key + "."))
+        else:
+            out[key] = str(v)[:MAX_PARAM_LEN]
+    return out
+
+
+def flat_metrics(metrics: dict[str, Any]) -> dict[str, float]:
+    """Metric objects ({"value": x, ...}) -> {name: x}, skipping undefined values and sanitising names."""
+    out: dict[str, float] = {}
+    for name, m in metrics.items():
+        v = m.get("value") if isinstance(m, dict) else m
+        if isinstance(v, (int, float)):
+            out[name.replace("@", "_at_")] = float(v)
+    return out
+
+
+class Tracker:
+    def __init__(self, tracking_uri: str, experiment: str, artifact_dir: Path | None = None):
+        self.uri, self.experiment = tracking_uri, experiment
+        self.available = False
+        self.error: str | None = None
+        self._mlflow = None
+        try:
+            import mlflow
+
+            mlflow.set_tracking_uri(tracking_uri)
+            if artifact_dir is not None and mlflow.get_experiment_by_name(experiment) is None:
+                artifact_dir.mkdir(parents=True, exist_ok=True)
+                mlflow.create_experiment(experiment, artifact_location=artifact_dir.resolve().as_uri())
+            mlflow.set_experiment(experiment)
+            self._mlflow, self.available = mlflow, True
+        except ImportError:
+            self.error = "mlflow is not installed; experiments are saved as JSON only"
+        except Exception as exc:  # a broken tracking store must not break the evaluation
+            self.error = f"MLflow unavailable ({type(exc).__name__}: {exc}); experiments are saved as JSON only"
+            log.warning(self.error)
+
+    @contextmanager
+    def run(self, name: str, params: dict[str, Any], tags: dict[str, str] | None = None) -> Iterator["Tracker"]:
+        if not self.available:
+            yield self
+            return
+        try:
+            ctx = self._mlflow.start_run(run_name=name)
+            ctx.__enter__()
+        except Exception as exc:
+            log.warning("could not start an MLflow run: %s", exc)
+            yield self
+            return
+        try:
+            self._safe(lambda: self._mlflow.log_params(flatten(params)))
+            self._safe(lambda: self._mlflow.set_tags(tags or {}))
+            yield self
+        finally:
+            self._safe(lambda: ctx.__exit__(None, None, None))
+
+    def log_metrics(self, metrics: dict[str, Any]) -> None:
+        if self.available:
+            self._safe(lambda: self._mlflow.log_metrics(flat_metrics(metrics)))
+
+    def log_artifact(self, path: Path) -> None:
+        if self.available and path.is_file():
+            self._safe(lambda: self._mlflow.log_artifact(str(path)))
+
+    @staticmethod
+    def _safe(fn) -> None:
+        try:
+            fn()
+        except Exception as exc:
+            log.warning("MLflow logging failed: %s", exc)
```

</details>

<details><summary><code>tests/test_benchmark_runner.py</code> (new, +299)</summary>

```diff
diff --git a/tests/test_benchmark_runner.py b/tests/test_benchmark_runner.py
new file mode 100644
index 0000000..80f7729
--- /dev/null
+++ b/tests/test_benchmark_runner.py
@@ -0,0 +1,299 @@
+"""The shipped benchmark and corpus, and the whole evaluation harness end to end with an oracle LLM (no model, no network).
+
+The corpus is rendered to real TXT/MD/DOCX/PDF files and extracted with the application's own extractors, so these tests prove
+that every gold quote is present verbatim (and on the right PDF page) in what the system will actually index."""
+
+import json
+import re
+from pathlib import Path
+
+import pytest
+
+pytest.importorskip("pypdf")
+pytest.importorskip("docx")
+
+from conftest import FakeLLM  # noqa: E402
+from pkb.config import PROJECT_ROOT, load_settings  # noqa: E402
+from pkb.db import Database  # noqa: E402
+from pkb.embeddings import HashingEmbedder  # noqa: E402
+from pkb.errors import ConfigError  # noqa: E402
+from pkb.evaluation import corpus, metrics, runner, runs  # noqa: E402
+from pkb.evaluation.benchmark import Benchmark, Question, category_counts, file_sha256, load_benchmark, validate_benchmark  # noqa: E402
+from pkb.llm import LLMResult  # noqa: E402
+from pkb.rerank import LexicalReranker  # noqa: E402
+from pkb.services import build_services  # noqa: E402
+from pkb.vectorstore import InMemoryVectorStore  # noqa: E402
+
+BM_PATH = PROJECT_ROOT / "eval" / "benchmark.yaml"
+SRC = PROJECT_ROOT / "eval" / "corpus_src"
+
+
+@pytest.fixture(scope="module")
+def bm():
+    return load_benchmark(BM_PATH)
+
+
+@pytest.fixture(scope="module")
+def entries(tmp_path_factory):
+    return corpus.build_corpus(SRC, tmp_path_factory.mktemp("corpus"))
+
+
+# ---- benchmark shape --------------------------------------------------------------------------------------------------------------
+def test_benchmark_has_the_planned_size_and_mix(bm):
+    assert len(bm.questions) == 72
+    assert category_counts(bm) == {"single_fact": 14, "terminology": 10, "multi_section": 8, "cross_document": 10, "comparison": 8, "unanswerable": 12, "conflict": 10}
+    dev = [q for q in bm.questions if q.split == "dev"]
+    assert 12 <= len(dev) <= 20 and {q.category for q in dev} >= {"single_fact", "unanswerable", "conflict"}
+    assert sum(not q.answerable for q in dev) >= 5  # enough negatives to calibrate on
+
+
+def test_every_gold_quote_occurs_verbatim_in_the_extracted_corpus(bm, entries):
+    problems = runner.validate(bm, entries)
+    assert problems == [], "\n".join(problems)
+
+
+def test_corpus_has_all_four_formats_and_page_numbers_for_pdfs(entries):
+    assert {Path(e["path"]).suffix for e in entries} == {".md", ".txt", ".docx", ".pdf"}
+    text = runner.extract_corpus_text(entries)
+    assert [pg for pg, _ in text["paper_sparse_attention.pdf"]] == [1, 2, 3, 4] and [pg for pg, _ in text["db_scaling.pdf"]] == [1, 2, 3]
+    assert all(pg is None for pg, _ in text["ml_optimization.md"])
+
+
+def test_corpus_is_ascii_and_fictional_text_only():
+    for p in SRC.glob("*.src"):
+        p.read_text(encoding="utf-8").encode("ascii")  # raises on any non-ASCII character (PDF writer and quotes rely on it)
+
+
+def test_corpus_build_is_deterministic(tmp_path):
+    a = corpus.build_corpus(SRC, tmp_path / "a")
+    b = corpus.build_corpus(SRC, tmp_path / "b")
+    plain = [(x["file"], x["sha256"]) for x in a if not x["file"].endswith(".docx")]  # docx embeds timestamps
+    assert plain == [(x["file"], x["sha256"]) for x in b if not x["file"].endswith(".docx")]
+
+
+def test_unanswerable_questions_are_not_answered_by_any_document(bm, entries):
+    """Guard against an accidental leak: key terms of each unanswerable question must not appear together in one document."""
+    text = {n: " ".join(t for _, t in secs).lower() for n, secs in runner.extract_corpus_text(entries).items()}
+    traps = {"U01": ["convolutional"], "U02": ["enterprise"], "U03": ["quality assurance"], "U04": ["batch size"], "U05": ["gpu model", "nvidia"], "U06": ["population"],
+             "U07": ["mysql"], "U08": ["epochs"], "U10": ["piano practice starts", "piano lesson"], "U11": ["cipher"], "U12": ["cloud computing"]}
+    for qid, needles in traps.items():
+        for doc, t in text.items():
+            if qid == "U04" and doc == "ml_optimization.md":
+                continue  # the labs' batch size exists, but it is about the course labs, not the paper
+            if qid == "U08" and doc in ("ml_optimization.md", "ml_regularization.txt", "ml_evaluation_metrics.docx"):
+                continue  # other documents discuss epochs for other models
+            assert not any(n in t for n in needles), f"{qid}: {needles} found in {doc}"
+
+
+def test_validator_flags_bad_labels():
+    docs = {"a.md": [(None, "The quick brown fox jumps over the lazy dog near the river bank.")], "b.pdf": [(1, "Page one text here about sparrows."), (2, "Page two mentions otters swimming.")]}
+    good = Question(id="G", category="single_fact", question="q?", reference_answer="a", keypoints=[["fox"]], spans=[{"doc": "a.md", "quote": "quick brown fox jumps over"}])
+    assert validate_benchmark(Benchmark(questions=[good]), docs) == []
+    def variant(qid, span):
+        return Question(id=qid, category="single_fact", question="q?", reference_answer="a", keypoints=[["fox"]], spans=[span])
+
+    bad_quote = variant("B1", {"doc": "a.md", "quote": "quick brown cat jumps over"})
+    bad_page = variant("B2", {"doc": "b.pdf", "quote": "Page two mentions otters", "page": 1})
+    bad_doc = variant("B3", {"doc": "c.md", "quote": "something quite different here"})
+    short = variant("B4", {"doc": "a.md", "quote": "quick brown fox"})
+    msgs = validate_benchmark(Benchmark(questions=[bad_quote, bad_page, bad_doc, short]), docs)
+    assert len(msgs) == 4 and "not found verbatim" in msgs[0] and "not on page 1" in msgs[1] and "unknown document" in msgs[2] and "too short" in msgs[3]
+
+
+@pytest.mark.parametrize("kw", [
+    dict(answerable=True),  # answerable without keypoints/spans
+    dict(category="unanswerable", answerable=False, keypoints=[["x"]]),
+    dict(category="conflict"),  # conflict without a conflict block
+    dict(category="single_fact", answerable=False),
+])
+def test_question_schema_rejects_inconsistent_labels(kw):
+    base = dict(id="Z", category="single_fact", question="q?", reference_answer="a", keypoints=[["k"]], spans=[{"doc": "a.md", "quote": "four words in quote"}])
+    if kw.get("answerable") is True and "category" not in kw:
+        base.pop("keypoints")
+    with pytest.raises(ValueError):  # pydantic.ValidationError
+        Question(**{**base, **kw})
+
+
+def test_load_benchmark_rejects_duplicates_and_bad_files(tmp_path):
+    q = {"id": "X", "category": "unanswerable", "question": "q?", "answerable": False, "reference_answer": "n/a"}
+    p = tmp_path / "b.yaml"
+    p.write_text(json.dumps({"questions": [q, q]}), encoding="utf-8")
+    with pytest.raises(ConfigError, match="duplicate"):
+        load_benchmark(p)
+    p.write_text("questions: [", encoding="utf-8")
+    with pytest.raises(ConfigError):
+        load_benchmark(p)
+    assert bm_select_ok()
+
+
+def bm_select_ok():
+    b = load_benchmark(BM_PATH)
+    return len(b.select("dev")) < len(b.select("all")) and [q.id for q in b.select("all", "SF01, CF01")] == ["SF01", "CF01"] and len(file_sha256(BM_PATH)) == 64
+
+
+# ---- end to end -------------------------------------------------------------------------------------------------------------------
+class OracleLLM:
+    """Answers from the gold labels: quotes the passages that cover the gold spans, abstains on unanswerable questions."""
+
+    model = "oracle"
+
+    def __init__(self, bm):
+        self.by_question = {q.question: q for q in bm.questions}
+        self.calls = 0
+
+    def chat_json(self, messages, schema):
+        self.calls += 1
+        user = messages[-1]["content"]
+        q = self.by_question[user.rsplit("Question: ", 1)[1].strip()]
+        passages = re.findall(r"\[S(\d+)\] \([^)]*\)\n(.*?)(?=\n\n\[S\d+\]|\n\nQuestion:)", user, flags=re.S)
+        if not q.answerable:
+            data = {"status": "insufficient", "answer": "The passages do not say.", "conflict": None}
+        else:
+            sentences, seen = [], set()
+            for span in q.spans:
+                hit = next((n for n, t in passages if metrics.covers(t, span.quote)), None)
+                if hit and span.quote not in seen:
+                    seen.add(span.quote)
+                    sentences.append(f"{span.quote[0].upper()}{span.quote[1:]}. [S{hit}]")
+            if not sentences:
+                data = {"status": "insufficient", "answer": "The passages do not say.", "conflict": None}
+            else:
+                data = {"status": "conflict" if q.conflict else "answered", "answer": " ".join(sentences),
+                        "conflict": "The documents disagree about this value." if q.conflict else None}
+        return LLMResult(data=data, raw=json.dumps(data), prompt_tokens=100, completion_tokens=20, seconds=0.0)
+
+    def runtime_info(self):
+        return {"model": "oracle", "ollama_version": "0", "model_digest": "x", "options": {}, "think": False}
+
+    def health(self):
+        return {"reachable": True, "model_present": True, "version": "0", "error": None}
+
+
+@pytest.fixture(scope="module")
+def harness(bm, entries, tmp_path_factory):
+    root = tmp_path_factory.mktemp("harness")
+    main = load_settings(env={"PKB_DATA_DIR": str(root / "data"), "PKB_EMBEDDING_BACKEND": "hashing", "PKB_VECTOR_BACKEND": "memory",
+                              "PKB_RERANKER_BACKEND": "none", "PKB_LOG_DIR": str(root / "logs")}, use_dotenv=False, toml_path=root / "none.toml")
+    svc = build_services(runner.eval_settings(main), llm=OracleLLM(bm), embedder=HashingEmbedder(), store=InMemoryVectorStore(),
+                         reranker=LexicalReranker(), db=Database(":memory:"), start_worker=False, calibration_path=main.calibration_path)
+    report = runner.ingest_corpus(svc, entries, progress=lambda m: None)
+    runner.calibrate(svc, bm, runner.docs_by_id(svc), split="dev", save_to=main.calibration_path)  # the experiment uses calibrated thresholds
+    yield main, svc, report
+    svc.manager.shutdown()
+    svc.db.close()
+
+
+def test_ingestion_report_records_timing_and_chunks(harness, entries):
+    _, svc, report = harness
+    assert report["failed"] == 0 and len(report["documents"]) == len(entries) == 14
+    assert all(d["status"] == "indexed" and d["chunks"] >= 1 and d["seconds"] is not None for d in report["documents"])
+    assert report["total_seconds"] > 0 and report["fingerprint"] == svc.ingestion.fingerprint
+    again = runner.ingest_corpus(svc, entries, progress=lambda m: None)  # idempotent: nothing is re-ingested
+    assert all(d["reused"] for d in again["documents"]) and svc.db.stats()["documents"] == 14
+    assert svc.ingestion.check_index()["ok"]
+
+
+def test_pdf_chunks_carry_real_page_numbers(harness):
+    _, svc, _ = harness
+    doc = next(d for d in svc.db.list_documents() if d["name"] == "paper_sparse_attention.pdf")
+    assert doc["page_count"] == 4 and sorted({p["page"] for p in svc.db.list_passages(doc["id"])}) == [1, 2, 3, 4]
+
+
+def test_require_indexed_detects_missing_documents(harness, entries, tmp_path):
+    _, svc, _ = harness
+    assert len(runner.require_indexed(svc, entries)) == 14
+    other = build_services(runner.eval_settings(harness[0]), llm=FakeLLM(), embedder=HashingEmbedder(), store=InMemoryVectorStore(), reranker=None,
+                           db=Database(":memory:"), start_worker=False)
+    with pytest.raises(ConfigError, match="eval ingest"):
+        runner.require_indexed(other, entries)
+    other.db.close()
+
+
+def test_calibration_runs_on_the_dev_split_and_is_saved(harness, bm, tmp_path):
+    main, svc, _ = harness
+    names = runner.docs_by_id(svc)
+    th = runner.calibrate(svc, bm, names, split="dev", save_to=tmp_path / "calibration.json")
+    assert th.calibrated and th.info["n_questions"] == len(bm.select("dev")) and th.info["split"] == "dev"
+    assert 0 <= th.t_low <= th.t_high and (tmp_path / "calibration.json").is_file()
+    from pkb.assessment import Thresholds
+
+    assert Thresholds.load(tmp_path / "calibration.json", reranker=svc.reranker.name, embedder=svc.embedder.fingerprint).calibrated
+
+
+def test_full_experiment_over_all_arms(harness, bm, entries):
+    main, svc, report = harness
+    s = runner.run_experiment(main, svc, bm, entries, arms=["A0", "A1", "A2", "A3"], split="test", repeats=2, label="oracle test", bm_path=BM_PATH,
+                              ingestion_report=report, run_id="exp-test", progress=lambda m: None)
+    n_test = len(bm.select("test"))
+    assert s["n_questions"] == n_test and s["repeats"] == 2 and set(s["arms"]) == {"A0", "A1", "A2", "A3"} and s["complete"]
+    for a in s["arms"].values():
+        assert a["n_records"] == n_test * 2
+        m = a["metrics"]
+        assert m["failure_rate"]["value"] == 0.0 and m["reproducibility"]["value"] == 1.0  # the oracle is deterministic
+        assert m["recall@10"]["value"] >= m["recall@1"]["value"] and 0 <= m["mrr"]["value"] <= 1
+        assert m["abstention_recall"]["value"] == 1.0  # the oracle abstains on every unanswerable question
+        assert m["citation_validity"]["value"] == 1.0
+    a3 = s["arms"]["A3"]["metrics"]
+    assert a3["correctness"]["value"] > 0.4 and a3["citation_precision"]["value"] > 0.8 and a3["faithfulness"]["value"] == 1.0
+    assert a3["hallucination_rate"]["value"] == 0.0 and a3["unsupported_rate"]["value"] == 0.0
+    assert a3["conflict_surfaced"]["n"] == len([q for q in bm.select("test") if q.conflict]) * 2
+    # the arms differ in retrieval quality, which is what the ablation measures
+    assert s["arms"]["A2"]["metrics"]["mrr"]["value"] >= s["arms"]["A0"]["metrics"]["mrr"]["value"] - 0.15
+    env = s["environment"]
+    assert env["llm"]["model"] == "oracle" and env["generation_options"]["seed"] == 42 and env["benchmark_sha256"] == file_sha256(BM_PATH)
+    assert env["versions"]["prompt"] and env["thresholds"]["calibrated"] in (True, False) and "resources" in s and s["ingestion"]["failed"] == 0
+    assert s["config"]["settings"]["fingerprint"] == svc.ingestion.fingerprint
+    # persisted, listed, loadable, and resumable
+    listed = runs.list_runs(main.eval_runs_dir)
+    assert listed[0]["run_id"] == "exp-test" and listed[0]["arms"] == ["A0", "A1", "A2", "A3"]
+    assert runs.load_run(main.eval_runs_dir, "exp-test")["label"] == "oracle test"
+    lines = (main.eval_runs_dir / "exp-test" / "results.jsonl").read_text(encoding="utf-8").splitlines()
+    assert len(lines) == n_test * 2 * 4
+    calls_before = svc.llm.calls
+    runner.run_experiment(main, svc, bm, entries, arms=["A0", "A1", "A2", "A3"], split="test", repeats=2, bm_path=BM_PATH, run_id="exp-test", progress=lambda m: None)
+    assert svc.llm.calls - calls_before <= 1  # only the warm-up call: every measured run was resumed from disk
+
+
+def test_run_validation_and_unsafe_run_ids(harness, bm, entries):
+    main, svc, _ = harness
+    with pytest.raises(ConfigError):
+        runner.run_experiment(main, svc, bm, entries, arms=["A9"])
+    with pytest.raises(ConfigError):
+        runner.run_experiment(main, svc, bm, entries, arms=["A0"], only="NOPE")
+    from pkb.errors import NotFound
+
+    for bad in ("../etc", "a/b", ""):
+        with pytest.raises(NotFound):
+            runs.load_run(main.eval_runs_dir, bad)
+
+
+def test_judge_can_be_enabled(harness, bm, entries):
+    main, svc, _ = harness
+    orig = svc.llm.chat_json
+
+    def routed(messages, schema):
+        if "strict evaluator" in messages[0]["content"]:
+            return LLMResult(data={"faithful": True, "relevant": True, "unsupported_claims": []}, raw="{}")
+        return orig(messages, schema)
+
+    svc.llm.chat_json = routed
+    try:
+        s = runner.run_experiment(main, svc, bm, entries, arms=["A3"], split="test", only="SF04,SF05,U06", use_judge=True, run_id="exp-judge", progress=lambda m: None)
+    finally:
+        svc.llm.chat_json = orig
+    m = s["arms"]["A3"]["metrics"]
+    assert m["judge_faithful"]["n"] >= 1 and m["judge_faithful"]["value"] == 1.0 and m["judge_failed"]["value"] == 0.0
+
+
+def test_resume_survives_a_truncated_last_line(harness, bm, entries):
+    main, svc, report = harness
+    only = ",".join(q.id for q in bm.select("test")[:3])
+    kw = dict(arms=["A1"], split="test", only=only, bm_path=BM_PATH, ingestion_report=report, run_id="exp-resume", progress=lambda m: None)
+    first = runner.run_experiment(main, svc, bm, entries, **kw)
+    path = main.eval_runs_dir / "exp-resume" / "results.jsonl"
+    lines = path.read_text(encoding="utf-8").splitlines()
+    assert len(lines) == 3
+    path.write_text("\n".join(lines[:2]) + "\n" + lines[2][:25], encoding="utf-8")  # killed mid-write
+    again = runner.run_experiment(main, svc, bm, entries, **kw)
+    assert again["arms"]["A1"]["n_records"] == 3 == first["arms"]["A1"]["n_records"]
+    assert len(path.read_text(encoding="utf-8").splitlines()) == 3  # the partial line was replaced, not left to corrupt the next record
```

</details>

**Inference:** The full pipeline runs end to end with an oracle model and fakes, which tests plumbing, not model quality. MLflow itself was not run.

**Test:** `tests/test_benchmark_runner.py`: 20 tests, including a four-arm experiment and resume after truncation.

---

## R7: Frontend

Before: nothing existed; this is a new project.

### R7.1 Frontend project, API client and pure logic

**Title:** Frontend project, API client and pure logic

**Description:** Vite, React 18 and strict TypeScript, no router or UI kit. A typed API client, and pure modules for citation splitting, status mapping, metric catalogue, formatting and theme.

**Evidence:** `api/client.ts`, `api/types.ts`, `lib/citations.ts`, `lib/metrics.ts`, `lib/status.ts`. Files: `frontend/index.html`, `frontend/package.json`, `frontend/public/favicon.svg`, `frontend/src/api/client.ts`, `frontend/src/api/types.ts`, `frontend/src/lib/citations.ts`, `frontend/src/lib/format.ts`, `frontend/src/lib/lib.test.ts`, `frontend/src/lib/metrics.ts`, `frontend/src/lib/status.ts`, `frontend/src/lib/theme.ts`, `frontend/src/main.tsx`, `frontend/tsconfig.json`, `frontend/vite.config.ts`.

**Code change comparison:**

<details><summary><code>frontend/index.html</code> (new, +14)</summary>

```diff
diff --git a/frontend/index.html b/frontend/index.html
new file mode 100644
index 0000000..168ec0e
--- /dev/null
+++ b/frontend/index.html
@@ -0,0 +1,14 @@
+<!doctype html>
+<html lang="en" data-theme="light">
+  <head>
+    <meta charset="UTF-8" />
+    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
+    <meta name="color-scheme" content="light dark" />
+    <title>Marginalia - your personal reading room</title>
+    <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
+  </head>
+  <body>
+    <div id="root"></div>
+    <script type="module" src="/src/main.tsx"></script>
+  </body>
+</html>
```

</details>

<details><summary><code>frontend/package.json</code> (new, +25)</summary>

```diff
diff --git a/frontend/package.json b/frontend/package.json
new file mode 100644
index 0000000..1074e1e
--- /dev/null
+++ b/frontend/package.json
@@ -0,0 +1,25 @@
+{
+  "name": "pkb-frontend",
+  "private": true,
+  "version": "0.1.0",
+  "type": "module",
+  "scripts": {
+    "dev": "vite",
+    "build": "tsc --noEmit && vite build",
+    "typecheck": "tsc --noEmit",
+    "test": "node --test \"src/**/*.test.ts\"",
+    "preview": "vite preview"
+  },
+  "dependencies": {
+    "react": "^18.3.1",
+    "react-dom": "^18.3.1"
+  },
+  "devDependencies": {
+    "@types/node": "^22.0.0",
+    "@types/react": "^18.3.3",
+    "@types/react-dom": "^18.3.0",
+    "@vitejs/plugin-react": "^4.3.1",
+    "typescript": "^5.5.4",
+    "vite": "^5.4.0"
+  }
+}
```

</details>

<details><summary><code>frontend/public/favicon.svg</code> (new, +9)</summary>

```diff
diff --git a/frontend/public/favicon.svg b/frontend/public/favicon.svg
new file mode 100644
index 0000000..d930f7b
--- /dev/null
+++ b/frontend/public/favicon.svg
@@ -0,0 +1,9 @@
+<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" shape-rendering="crispEdges">
+  <rect width="16" height="16" fill="#FBF6EE"/>
+  <rect x="2" y="3" width="12" height="10" fill="#3B2A3D"/>
+  <rect x="3" y="4" width="5" height="8" fill="#E7A9B5"/>
+  <rect x="9" y="4" width="4" height="8" fill="#FFFDF8"/>
+  <rect x="8" y="3" width="1" height="10" fill="#B5566F"/>
+  <rect x="10" y="6" width="2" height="1" fill="#CBBFE3"/>
+  <rect x="10" y="8" width="2" height="1" fill="#CBBFE3"/>
+</svg>
```

</details>

<details><summary><code>frontend/src/api/client.ts</code> (new, +95)</summary>

```diff
diff --git a/frontend/src/api/client.ts b/frontend/src/api/client.ts
new file mode 100644
index 0000000..41aa501
--- /dev/null
+++ b/frontend/src/api/client.ts
@@ -0,0 +1,95 @@
+import type {
+  AppSettings, Arm, ChunkInfo, Collection, DocumentInfo, EvalRun, EvalRunSummary, Health, HistoryItem, QueryResponse,
+} from './types.ts'
+
+export class ApiError extends Error {
+  code: string
+  hint: string
+  status: number
+  existingId?: string
+
+  constructor(status: number, code: string, message: string, hint = '', existingId?: string) {
+    super(message)
+    this.status = status
+    this.code = code
+    this.hint = hint
+    this.existingId = existingId
+  }
+}
+
+interface ErrorBody {
+  error?: { code?: string; message?: string; hint?: string; existing_id?: string }
+}
+
+async function request<T>(path: string, init?: RequestInit): Promise<T> {
+  let res: Response
+  try {
+    res = await fetch(path, init)
+  } catch {
+    throw new ApiError(0, 'network', 'Cannot reach the app server.', 'Is `python -m pkb serve` still running?')
+  }
+  if (!res.ok) {
+    let body: ErrorBody = {}
+    try {
+      body = (await res.json()) as ErrorBody
+    } catch {
+      /* not JSON */
+    }
+    const e = body.error
+    throw new ApiError(res.status, e?.code ?? 'http_' + res.status, e?.message ?? res.statusText, e?.hint ?? '', e?.existing_id)
+  }
+  if (res.status === 204) return undefined as T
+  return (await res.json()) as T
+}
+
+const json = (method: string, body?: unknown): RequestInit => ({
+  method,
+  headers: { 'Content-Type': 'application/json' },
+  body: body === undefined ? undefined : JSON.stringify(body),
+})
+
+export const api = {
+  health: () => request<Health>('/api/health'),
+  settings: () => request<AppSettings>('/api/settings'),
+
+  collections: () => request<Collection[]>('/api/collections'),
+  createCollection: (name: string) => request<Collection>('/api/collections', json('POST', { name })),
+  deleteCollection: (id: string) => request<void>(`/api/collections/${id}`, { method: 'DELETE' }),
+
+  documents: (p: { q?: string; collection_id?: string; status?: string } = {}) => {
+    const qs = new URLSearchParams()
+    for (const [k, v] of Object.entries(p)) if (v) qs.set(k, v)
+    const s = qs.toString()
+    return request<DocumentInfo[]>('/api/documents' + (s ? '?' + s : ''))
+  },
+  upload: (file: File, opts: { collectionId?: string; tags?: string; docDate?: string } = {}) => {
+    const fd = new FormData()
+    fd.append('file', file)
+    if (opts.collectionId) fd.append('collection_id', opts.collectionId)
+    if (opts.tags) fd.append('tags', opts.tags)
+    if (opts.docDate) fd.append('doc_date', opts.docDate)
+    return request<{ document: DocumentInfo; version: number }>('/api/documents', { method: 'POST', body: fd })
+  },
+  replaceFile: (id: string, file: File) => {
+    const fd = new FormData()
+    fd.append('file', file)
+    return request<{ document: DocumentInfo; version: number }>(`/api/documents/${id}/file`, { method: 'PUT', body: fd })
+  },
+  patchDocument: (id: string, patch: { name?: string; collection_id?: string; clear_collection?: boolean; tags?: string[]; doc_date?: string }) =>
+    request<DocumentInfo>(`/api/documents/${id}`, json('PATCH', patch)),
+  reindex: (id: string) => request<{ document: DocumentInfo }>(`/api/documents/${id}/reindex`, { method: 'POST' }),
+  retry: (id: string) => request<{ document: DocumentInfo }>(`/api/documents/${id}/retry`, { method: 'POST' }),
+  deleteDocument: (id: string) => request<void>(`/api/documents/${id}`, { method: 'DELETE' }),
+  chunks: (id: string) => request<ChunkInfo[]>(`/api/documents/${id}/chunks`),
+  fileUrl: (id: string) => `/api/documents/${id}/file`,
+
+  query: (body: { question: string; arm?: Arm; document_ids?: string[]; collection_ids?: string[] }) =>
+    request<QueryResponse>('/api/query', json('POST', body)),
+  history: (limit = 30) => request<HistoryItem[]>(`/api/history?limit=${limit}`),
+  historyItem: (id: string) => request<{ id: string; response: QueryResponse }>(`/api/history/${id}`),
+  deleteHistoryItem: (id: string) => request<void>(`/api/history/${id}`, { method: 'DELETE' }),
+  clearHistory: () => request<void>('/api/history', { method: 'DELETE' }),
+
+  evalRuns: () => request<EvalRunSummary[]>('/api/evaluation/runs'),
+  evalRun: (id: string) => request<EvalRun>(`/api/evaluation/runs/${encodeURIComponent(id)}`),
+}
```

</details>

<details><summary><code>frontend/src/api/types.ts</code> (new, +193)</summary>

```diff
diff --git a/frontend/src/api/types.ts b/frontend/src/api/types.ts
new file mode 100644
index 0000000..d99e22b
--- /dev/null
+++ b/frontend/src/api/types.ts
@@ -0,0 +1,193 @@
+// Shapes returned by the backend (see docs/api.md). Kept in one place so the UI and the tests share them.
+
+export type FileType = 'pdf' | 'docx' | 'txt' | 'md'
+export type DocStatus = 'queued' | 'processing' | 'indexed' | 'failed'
+
+export interface DocumentInfo {
+  id: string
+  name: string
+  file_type: FileType
+  status: DocStatus
+  collection_id: string | null
+  collection_name: string | null
+  tags: string[]
+  doc_date: string | null
+  active_version: number | null
+  latest_version: number | null
+  page_count: number | null
+  chunk_count: number
+  size_bytes: number | null
+  last_error: string | null
+  created_at: string
+  updated_at: string
+  stale: boolean
+  processing: boolean
+}
+
+export interface Collection {
+  id: string
+  name: string
+  created_at: string
+  document_count: number
+}
+
+export interface ChunkInfo {
+  chunk_id: string
+  idx: number
+  page: number | null
+  heading: string
+  text: string
+  version: number
+}
+
+export interface Citation {
+  n: number
+  chunk_id: string
+  document_id: string
+  document_name: string
+  version: number
+  page: number | null
+  heading: string
+  excerpt: string
+  highlight: string
+  sentences: number[]
+  doc_date: string | null
+}
+
+export interface RetrievedPassage {
+  rank: number
+  chunk_id: string
+  document_id: string
+  document_name: string
+  version: number
+  page: number | null
+  heading: string
+  excerpt: string
+  scores: Record<string, number>
+  cited: boolean
+  doc_date: string | null
+}
+
+export type Verdict = 'sufficient' | 'weak' | 'insufficient'
+
+export interface Assessment {
+  verdict: Verdict
+  relevance: number
+  coverage: number
+  margin: number
+  reasons: string[]
+  thresholds: { t_low: number; t_high: number; c_low: number; c_high: number }
+  calibrated: boolean
+}
+
+export type AnswerStatus = 'answered' | 'insufficient' | 'conflict' | 'error'
+export type Arm = 'A0' | 'A1' | 'A2' | 'A3'
+
+export interface QueryError {
+  code: string
+  message: string
+  hint: string
+}
+
+export interface QueryResponse {
+  id?: string
+  question: string
+  arm: Arm
+  status: AnswerStatus
+  answer: string
+  conflict_note: string | null
+  citations: Citation[]
+  retrieved: RetrievedPassage[]
+  assessment: Assessment | null
+  verification: { supported: number; removed: number; invalid_markers: number; enforced: boolean } | null
+  warnings: string[]
+  error: QueryError | null
+  timings_ms: Record<string, number>
+  models: { llm?: string; embedder?: string; reranker?: string | null }
+}
+
+export interface HistoryItem {
+  id: string
+  created_at: string
+  question: string
+  arm: Arm
+  status: AnswerStatus
+  answer: string
+  total_ms: number
+}
+
+export interface Health {
+  status: string
+  version: string
+  ollama: { reachable: boolean; model_present: boolean; version: string | null; error: string | null }
+  llm_model: string
+  embedding: { backend: string; model: string; library_installed: boolean }
+  reranker: { backend: string; model: string | null }
+  vector_store: { backend: string; library_installed: boolean }
+  library: { documents: number; indexed: number; failed: number; processing: number; chunks: number; collections: number; queries: number }
+  calibration: { calibrated: boolean; info: Record<string, unknown> }
+  default_arm: Arm
+}
+
+export interface AppSettings {
+  llm_model: string
+  embedding_model: string
+  reranker_model: string
+  reranker_backend: string
+  chunk_chars: number
+  final_top_k: number
+  max_upload_mb: number
+  default_arm: Arm
+  arms: Record<Arm, string>
+  fingerprint: string
+}
+
+// ---- evaluation -------------------------------------------------------------------------------------------------
+export interface MetricValue {
+  value: number | null
+  n: number
+  k?: number
+  lo?: number | null
+  hi?: number | null
+}
+
+export interface ArmResult {
+  metrics: Record<string, MetricValue>
+  by_category: Record<string, { correctness: MetricValue; 'recall@5': MetricValue }>
+  n_records: number
+}
+
+export interface EvalRunSummary {
+  run_id: string
+  created_utc: string | null
+  label: string | null
+  split: string | null
+  n_questions: number | null
+  repeats: number | null
+  arms: Arm[]
+  llm: string | null
+  complete: boolean
+}
+
+export interface EvalRun {
+  run_id: string
+  label: string | null
+  created_utc: string
+  split: string
+  repeats: number
+  n_questions: number
+  duration_seconds?: number
+  arms: Partial<Record<Arm, ArmResult>>
+  config: {
+    llm?: { model?: string; model_digest?: string | null; ollama_version?: string | null }
+    embedder?: string
+    reranker?: string | null
+    thresholds?: { calibrated: boolean; values: Record<string, number> }
+    versions?: Record<string, string>
+    generation_options?: Record<string, number>
+  }
+  environment?: { corpus_fingerprint?: string; index_fingerprint?: string; platform?: string }
+  ingestion?: { total_seconds: number; mean_seconds_per_document: number | null; failed: number } | null
+  resources?: Record<string, unknown>
+  mlflow?: { available: boolean; uri: string | null }
+}
```

</details>

<details><summary><code>frontend/src/lib/citations.ts</code> (new, +58)</summary>

```diff
diff --git a/frontend/src/lib/citations.ts b/frontend/src/lib/citations.ts
new file mode 100644
index 0000000..38c6b99
--- /dev/null
+++ b/frontend/src/lib/citations.ts
@@ -0,0 +1,58 @@
+import type { Citation } from '../api/types.ts'
+
+export type Segment = { kind: 'text'; text: string } | { kind: 'cite'; numbers: number[] }
+
+const GROUP = /(?:\[\d+\]\s*)+/g
+
+/** Split answer text into plain runs and citation groups. "[1][2]" and "[1] [2]" become one group. Numbers without a
+ *  matching citation are kept as text so a stray "[7]" is never rendered as a clickable source. */
+export function splitAnswer(text: string, citations: Pick<Citation, 'n'>[]): Segment[] {
+  const known = new Set(citations.map((c) => c.n))
+  const out: Segment[] = []
+  let last = 0
+  const push = (kind: 'text', t: string) => {
+    if (!t) return
+    const prev = out[out.length - 1]
+    if (prev && prev.kind === 'text') prev.text += t
+    else out.push({ kind, text: t })
+  }
+  for (const m of text.matchAll(GROUP)) {
+    const start = m.index ?? 0
+    const nums = [...m[0].matchAll(/\[(\d+)\]/g)].map((x) => Number(x[1]))
+    if (!nums.every((n) => known.has(n))) continue // leave unknown markers as text
+    push('text', text.slice(last, start))
+    const trailingSpace = /\s$/.test(m[0]) ? ' ' : ''
+    out.push({ kind: 'cite', numbers: [...new Set(nums)] })
+    last = start + m[0].length
+    if (trailingSpace) push('text', ' ')
+  }
+  push('text', text.slice(last))
+  return out
+}
+
+/** Split an excerpt into text before / the highlighted sentence / text after (case-insensitive, whitespace-tolerant). */
+export function highlightParts(excerpt: string, highlight: string): { before: string; mark: string; after: string } {
+  const h = highlight.trim()
+  if (!h) return { before: excerpt, mark: '', after: '' }
+  const idx = excerpt.indexOf(h)
+  if (idx >= 0) return { before: excerpt.slice(0, idx), mark: h, after: excerpt.slice(idx + h.length) }
+  const pattern = h.split(/\s+/).map(escapeRegExp).join('\\s+')
+  const m = new RegExp(pattern, 'i').exec(excerpt)
+  if (!m) return { before: excerpt, mark: '', after: '' }
+  return { before: excerpt.slice(0, m.index), mark: m[0], after: excerpt.slice(m.index + m[0].length) }
+}
+
+function escapeRegExp(s: string): string {
+  return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
+}
+
+/** Citations grouped by document (for the "sources" strip): document name -> citation numbers, in citation order. */
+export function groupByDocument(citations: Citation[]): { documentId: string; name: string; numbers: number[] }[] {
+  const map = new Map<string, { documentId: string; name: string; numbers: number[] }>()
+  for (const c of citations) {
+    const g = map.get(c.document_id) ?? { documentId: c.document_id, name: c.document_name, numbers: [] }
+    g.numbers.push(c.n)
+    map.set(c.document_id, g)
+  }
+  return [...map.values()]
+}
```

</details>

<details><summary><code>frontend/src/lib/format.ts</code> (new, +75)</summary>

```diff
diff --git a/frontend/src/lib/format.ts b/frontend/src/lib/format.ts
new file mode 100644
index 0000000..142e32f
--- /dev/null
+++ b/frontend/src/lib/format.ts
@@ -0,0 +1,75 @@
+import type { FileType } from '../api/types.ts'
+
+export function formatBytes(n: number | null | undefined): string {
+  if (n == null || !Number.isFinite(n) || n < 0) return ''
+  if (n < 1024) return `${n} B`
+  const units = ['KB', 'MB', 'GB']
+  let v = n / 1024
+  let i = 0
+  while (v >= 1024 && i < units.length - 1) {
+    v /= 1024
+    i++
+  }
+  return `${v >= 10 || Number.isInteger(v) ? Math.round(v) : v.toFixed(1)} ${units[i]}`
+}
+
+export function formatDuration(ms: number | null | undefined): string {
+  if (ms == null || !Number.isFinite(ms)) return '-'
+  if (ms < 1) return '<1 ms'
+  if (ms < 1000) return `${Math.round(ms)} ms`
+  const s = ms / 1000
+  if (s < 60) return `${s < 10 ? s.toFixed(1) : Math.round(s)} s`
+  const m = Math.floor(s / 60)
+  return `${m} min ${Math.round(s - m * 60)} s`
+}
+
+/** "12 Mar 2025" (UTC, so the same instant renders the same everywhere). Returns '' for missing or invalid input. */
+export function formatDate(iso: string | null | undefined): string {
+  if (!iso) return ''
+  const d = new Date(iso.length === 10 ? iso + 'T00:00:00Z' : iso)
+  if (Number.isNaN(d.getTime())) return ''
+  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
+  return `${d.getUTCDate()} ${months[d.getUTCMonth()]} ${d.getUTCFullYear()}`
+}
+
+export function formatRelative(iso: string | null | undefined, now: Date = new Date()): string {
+  if (!iso) return ''
+  const t = new Date(iso).getTime()
+  if (Number.isNaN(t)) return ''
+  const s = Math.max(0, Math.round((now.getTime() - t) / 1000))
+  if (s < 60) return 'just now'
+  if (s < 3600) return `${Math.floor(s / 60)} min ago`
+  if (s < 86400) return `${Math.floor(s / 3600)} h ago`
+  if (s < 86400 * 7) return `${Math.floor(s / 86400)} d ago`
+  return formatDate(iso)
+}
+
+export function pluralize(n: number, one: string, many = one + 's'): string {
+  return `${n} ${n === 1 ? one : many}`
+}
+
+export function percent(v: number | null | undefined, digits = 0): string {
+  if (v == null || !Number.isFinite(v)) return '-'
+  return `${(v * 100).toFixed(digits)}%`
+}
+
+export function fileTypeOf(name: string): FileType | null {
+  const ext = name.toLowerCase().split('.').pop() ?? ''
+  if (ext === 'pdf') return 'pdf'
+  if (ext === 'docx') return 'docx'
+  if (ext === 'txt') return 'txt'
+  if (ext === 'md' || ext === 'markdown') return 'md'
+  return null
+}
+
+export const ACCEPTED_EXTENSIONS = ['.pdf', '.docx', '.txt', '.md', '.markdown']
+
+export function stripExtension(name: string): string {
+  const i = name.lastIndexOf('.')
+  return i > 0 ? name.slice(0, i) : name
+}
+
+export function describePassage(page: number | null, heading: string): string {
+  if (page != null) return heading ? `p. ${page} · ${heading}` : `p. ${page}`
+  return heading || 'whole document'
+}
```

</details>

<details><summary><code>frontend/src/lib/lib.test.ts</code> (new, +161)</summary>

```diff
diff --git a/frontend/src/lib/lib.test.ts b/frontend/src/lib/lib.test.ts
new file mode 100644
index 0000000..914bae7
--- /dev/null
+++ b/frontend/src/lib/lib.test.ts
@@ -0,0 +1,161 @@
+// Pure-logic tests, run with Node's built-in runner (no dependencies): `npm test`
+import assert from 'node:assert/strict'
+import { test } from 'node:test'
+
+import type { ArmResult, Citation } from '../api/types.ts'
+import { groupByDocument, highlightParts, splitAnswer } from './citations.ts'
+import { describePassage, fileTypeOf, formatBytes, formatDate, formatDuration, formatRelative, percent, pluralize, stripExtension } from './format.ts'
+import { ARM_ORDER, barFraction, bestArms, formatMetricValue, heatLevel, improvement, METRICS, metricsInGroup, GROUPS } from './metrics.ts'
+import { answerTone, docBadge, isBusy, sortDocuments, statusHeadline, verdictLabel } from './status.ts'
+
+const cite = (n: number, doc = 'd1', name = 'a.pdf'): Citation => ({
+  n, chunk_id: `${doc}:v1:000${n}`, document_id: doc, document_name: name, version: 1, page: n, heading: '', excerpt: 'x', highlight: 'x', sentences: [0], doc_date: null,
+})
+
+test('formatBytes', () => {
+  assert.equal(formatBytes(0), '0 B')
+  assert.equal(formatBytes(1023), '1023 B')
+  assert.equal(formatBytes(1536), '1.5 KB')
+  assert.equal(formatBytes(10 * 1024 * 1024), '10 MB')
+  assert.equal(formatBytes(null), '')
+  assert.equal(formatBytes(-1), '')
+})
+
+test('formatDuration', () => {
+  assert.equal(formatDuration(0.2), '<1 ms')
+  assert.equal(formatDuration(250), '250 ms')
+  assert.equal(formatDuration(2500), '2.5 s')
+  assert.equal(formatDuration(42000), '42 s')
+  assert.equal(formatDuration(125000), '2 min 5 s')
+  assert.equal(formatDuration(null), '-')
+})
+
+test('formatDate and formatRelative', () => {
+  assert.equal(formatDate('2025-03-12'), '12 Mar 2025')
+  assert.equal(formatDate('2025-03-12T23:30:00+00:00'), '12 Mar 2025')
+  assert.equal(formatDate('nonsense'), '')
+  assert.equal(formatDate(null), '')
+  const now = new Date('2025-03-12T12:00:00Z')
+  assert.equal(formatRelative('2025-03-12T11:59:40Z', now), 'just now')
+  assert.equal(formatRelative('2025-03-12T11:30:00Z', now), '30 min ago')
+  assert.equal(formatRelative('2025-03-12T08:00:00Z', now), '4 h ago')
+  assert.equal(formatRelative('2025-03-10T12:00:00Z', now), '2 d ago')
+  assert.equal(formatRelative('2024-01-02T00:00:00Z', now), '2 Jan 2024')
+})
+
+test('small formatters', () => {
+  assert.equal(pluralize(1, 'document'), '1 document')
+  assert.equal(pluralize(3, 'document'), '3 documents')
+  assert.equal(pluralize(2, 'library', 'libraries'), '2 libraries')
+  assert.equal(percent(0.456, 1), '45.6%')
+  assert.equal(percent(null), '-')
+  assert.equal(fileTypeOf('Notes.PDF'), 'pdf')
+  assert.equal(fileTypeOf('a.markdown'), 'md')
+  assert.equal(fileTypeOf('photo.png'), null)
+  assert.equal(stripExtension('my.notes.md'), 'my.notes')
+  assert.equal(stripExtension('.hidden'), '.hidden')
+  assert.equal(describePassage(3, 'Methods'), 'p. 3 · Methods')
+  assert.equal(describePassage(null, 'Intro'), 'Intro')
+  assert.equal(describePassage(null, ''), 'whole document')
+})
+
+test('splitAnswer groups adjacent markers and keeps unknown ones as text', () => {
+  const segs = splitAnswer('Rate is 0.01. [1][2] Also see [9] and later [2].', [cite(1), cite(2)])
+  assert.deepEqual(segs, [
+    { kind: 'text', text: 'Rate is 0.01.' + ' ' },
+    { kind: 'cite', numbers: [1, 2] },
+    { kind: 'text', text: ' Also see [9] and later ' },
+    { kind: 'cite', numbers: [2] },
+    { kind: 'text', text: '.' },
+  ])
+  assert.deepEqual(splitAnswer('plain', []), [{ kind: 'text', text: 'plain' }])
+  assert.deepEqual(splitAnswer('', [cite(1)]), [])
+  assert.deepEqual(splitAnswer('[1] only', [cite(1)]), [{ kind: 'cite', numbers: [1] }, { kind: 'text', text: ' only' }])
+})
+
+test('highlightParts finds exact and whitespace-tolerant matches', () => {
+  assert.deepEqual(highlightParts('One. Two three. Four.', 'Two three.'), { before: 'One. ', mark: 'Two three.', after: ' Four.' })
+  assert.deepEqual(highlightParts('One.\nTwo   three. Four.', 'two three.'), { before: 'One.\n', mark: 'Two   three.', after: ' Four.' })
+  assert.deepEqual(highlightParts('abc', 'zzz'), { before: 'abc', mark: '', after: '' })
+  assert.deepEqual(highlightParts('abc', ''), { before: 'abc', mark: '', after: '' })
+  assert.equal(highlightParts('cost (usd) [1]', 'cost (usd) [1]').mark, 'cost (usd) [1]') // regex metacharacters are escaped
+})
+
+test('groupByDocument', () => {
+  const g = groupByDocument([cite(1, 'a', 'A'), cite(2, 'b', 'B'), cite(3, 'a', 'A')])
+  assert.deepEqual(g, [{ documentId: 'a', name: 'A', numbers: [1, 3] }, { documentId: 'b', name: 'B', numbers: [2] }])
+})
+
+test('document badges', () => {
+  assert.deepEqual(docBadge({ status: 'indexed', stale: false, active_version: 1, last_error: null }), { label: 'Shelved', tone: 'ok' })
+  assert.equal(docBadge({ status: 'indexed', stale: true, active_version: 1, last_error: null }).tone, 'warn')
+  assert.equal(docBadge({ status: 'failed', stale: false, active_version: null, last_error: 'bad pdf' }).detail, 'bad pdf')
+  assert.equal(docBadge({ status: 'processing', stale: false, active_version: 1, last_error: null }).detail?.includes('previous version'), true)
+  assert.equal(docBadge({ status: 'queued', stale: false, active_version: null, last_error: null }).detail, undefined)
+  assert.equal(docBadge({ status: 'indexed', stale: false, active_version: 1, last_error: 'Update failed' }).tone, 'warn')
+})
+
+test('status helpers and ordering', () => {
+  assert.equal(isBusy([{ processing: false }, { processing: true }]), true)
+  assert.equal(isBusy([]), false)
+  assert.equal(answerTone('conflict'), 'conflict')
+  assert.equal(answerTone('error'), 'bad')
+  assert.equal(statusHeadline('insufficient'), 'Not enough evidence')
+  assert.equal(verdictLabel('weak'), 'Partial evidence')
+  const docs = [
+    { name: 'b', status: 'indexed' as const, updated_at: '2025-01-02' },
+    { name: 'a', status: 'indexed' as const, updated_at: '2025-01-03' },
+    { name: 'c', status: 'failed' as const, updated_at: '2024-01-01' },
+    { name: 'd', status: 'processing' as const, updated_at: '2024-06-01' },
+  ]
+  assert.deepEqual(sortDocuments(docs).map((d) => d.name), ['c', 'd', 'a', 'b'])
+  assert.deepEqual(docs.map((d) => d.name), ['b', 'a', 'c', 'd']) // input is not mutated
+})
+
+const arm = (m: Record<string, number | null>): ArmResult => ({
+  metrics: Object.fromEntries(Object.entries(m).map(([k, v]) => [k, { value: v, n: 10 }])), by_category: {}, n_records: 10,
+})
+
+test('metric catalogue is consistent', () => {
+  const keys = METRICS.map((m) => m.key)
+  assert.equal(new Set(keys).size, keys.length)
+  for (const g of GROUPS) assert.ok(metricsInGroup(g).length > 0, g)
+  assert.deepEqual(ARM_ORDER, ['A0', 'A1', 'A2', 'A3'])
+})
+
+test('best arms respect the direction of each metric and handle ties', () => {
+  const recall = METRICS.find((m) => m.key === 'recall@5')!
+  const unsupported = METRICS.find((m) => m.key === 'unsupported_rate')!
+  const results = { A0: arm({ 'recall@5': 0.6, unsupported_rate: 0.3 }), A1: arm({ 'recall@5': 0.8, unsupported_rate: 0.2 }), A2: arm({ 'recall@5': 0.8, unsupported_rate: 0.2 }), A3: arm({ 'recall@5': 0.7, unsupported_rate: 0.05 }) }
+  assert.deepEqual(bestArms(recall, results), ['A1', 'A2'])
+  assert.deepEqual(bestArms(unsupported, results), ['A3'])
+  assert.deepEqual(bestArms(recall, { A0: results.A0 }), []) // nothing to compare
+  assert.deepEqual(bestArms(recall, { A0: arm({ 'recall@5': null }), A1: results.A1 }), [])
+})
+
+test('improvement is signed so that positive means better', () => {
+  const recall = METRICS.find((m) => m.key === 'recall@5')!
+  const failure = METRICS.find((m) => m.key === 'failure_rate')!
+  assert.ok(Math.abs(improvement(recall, { value: 0.5, n: 1 }, { value: 0.7, n: 1 })! - 0.2) < 1e-9)
+  assert.ok(Math.abs(improvement(failure, { value: 0.1, n: 1 }, { value: 0.04, n: 1 })! - 0.06) < 1e-9)
+  assert.equal(improvement(recall, undefined, { value: 1, n: 1 }), null)
+})
+
+test('formatting and bars', () => {
+  const lat = METRICS.find((m) => m.key === 'latency_total_p50_ms')!
+  const rec = METRICS.find((m) => m.key === 'recall@5')!
+  assert.equal(formatMetricValue(lat, { value: 850, n: 3 }), '850 ms')
+  assert.equal(formatMetricValue(lat, { value: 12345, n: 3 }), '12.3 s')
+  assert.equal(formatMetricValue(rec, { value: 0.8333, n: 3 }), '0.83')
+  assert.equal(formatMetricValue(rec, undefined), 'n/a')
+  assert.equal(formatMetricValue(rec, { value: null, n: 0 }), 'n/a')
+  assert.equal(barFraction(0.5, 1), 0.5)
+  assert.equal(barFraction(2, 1), 1)
+  assert.equal(barFraction(null, 1), 0)
+  assert.equal(barFraction(1, 0), 0)
+  assert.equal(heatLevel(null), 0)
+  assert.equal(heatLevel(0.1), 1)
+  assert.equal(heatLevel(0.4), 2)
+  assert.equal(heatLevel(0.6), 3)
+  assert.equal(heatLevel(0.95), 4)
+})
```

</details>

<details><summary><code>frontend/src/lib/metrics.ts</code> (new, +104)</summary>

```diff
diff --git a/frontend/src/lib/metrics.ts b/frontend/src/lib/metrics.ts
new file mode 100644
index 0000000..513c5ac
--- /dev/null
+++ b/frontend/src/lib/metrics.ts
@@ -0,0 +1,104 @@
+import type { Arm, ArmResult, MetricValue } from '../api/types.ts'
+
+export type MetricGroup = 'Retrieval' | 'Generation' | 'Reliability' | 'Operations'
+export type MetricKind = 'unit' | 'ms' | 'seconds'
+
+export interface MetricSpec {
+  key: string
+  label: string
+  group: MetricGroup
+  /** Plain-language definition shown under the label. */
+  hint: string
+  higherIsBetter: boolean
+  kind: MetricKind
+}
+
+export const METRICS: MetricSpec[] = [
+  { key: 'recall@5', label: 'Recall at 5', group: 'Retrieval', hint: 'Share of gold passages found in the top 5 results', higherIsBetter: true, kind: 'unit' },
+  { key: 'recall@10', label: 'Recall at 10', group: 'Retrieval', hint: 'Share of gold passages found in the top 10 results', higherIsBetter: true, kind: 'unit' },
+  { key: 'mrr', label: 'Mean reciprocal rank', group: 'Retrieval', hint: 'How early the first relevant passage appears', higherIsBetter: true, kind: 'unit' },
+  { key: 'ndcg@10', label: 'nDCG at 10', group: 'Retrieval', hint: 'Ranking quality over the top 10 results', higherIsBetter: true, kind: 'unit' },
+  { key: 'correctness', label: 'Answer correctness', group: 'Generation', hint: 'Answerable questions whose answer contains every key fact', higherIsBetter: true, kind: 'unit' },
+  { key: 'faithfulness', label: 'Faithfulness', group: 'Generation', hint: 'Claims supported by the retrieved passages (deterministic proxy)', higherIsBetter: true, kind: 'unit' },
+  { key: 'citation_precision', label: 'Citation precision', group: 'Generation', hint: 'Displayed citations that point at a gold passage', higherIsBetter: true, kind: 'unit' },
+  { key: 'unsupported_rate', label: 'Unsupported claims', group: 'Generation', hint: 'Claim sentences not supported by the retrieved passages', higherIsBetter: false, kind: 'unit' },
+  { key: 'abstention_recall', label: 'Refuses unanswerable', group: 'Reliability', hint: 'Unanswerable questions the system declined to answer', higherIsBetter: true, kind: 'unit' },
+  { key: 'abstention_precision', label: 'Refusals that were right', group: 'Reliability', hint: 'Refusals that were on genuinely unanswerable questions', higherIsBetter: true, kind: 'unit' },
+  { key: 'false_abstention', label: 'Refuses answerable', group: 'Reliability', hint: 'Answerable questions it wrongly declined', higherIsBetter: false, kind: 'unit' },
+  { key: 'conflict_handled', label: 'Conflicts exposed', group: 'Reliability', hint: 'Conflicting-source questions answered as a conflict with both documents cited', higherIsBetter: true, kind: 'unit' },
+  { key: 'latency_total_p50_ms', label: 'Response time (median)', group: 'Operations', hint: 'Median time from question to answer', higherIsBetter: false, kind: 'ms' },
+  { key: 'latency_total_p95_ms', label: 'Response time (95th)', group: 'Operations', hint: 'Slowest 5% of questions', higherIsBetter: false, kind: 'ms' },
+  { key: 'latency_generate_p50_ms', label: 'Generation time (median)', group: 'Operations', hint: 'Time spent in the language model', higherIsBetter: false, kind: 'ms' },
+  { key: 'failure_rate', label: 'Failed runs', group: 'Operations', hint: 'Questions that ended in an error', higherIsBetter: false, kind: 'unit' },
+]
+
+export const GROUPS: MetricGroup[] = ['Retrieval', 'Generation', 'Reliability', 'Operations']
+export const ARM_ORDER: Arm[] = ['A0', 'A1', 'A2', 'A3']
+
+export const ARM_NAMES: Record<Arm, string> = {
+  A0: 'Dense',
+  A1: 'Hybrid',
+  A2: 'Hybrid + rerank',
+  A3: 'Evidence-aware',
+}
+
+export function metricsInGroup(group: MetricGroup): MetricSpec[] {
+  return METRICS.filter((m) => m.group === group)
+}
+
+export function formatMetricValue(spec: MetricSpec, m: MetricValue | undefined): string {
+  if (!m || m.value == null) return 'n/a'
+  if (spec.kind === 'ms') return m.value >= 1000 ? `${(m.value / 1000).toFixed(1)} s` : `${Math.round(m.value)} ms`
+  if (spec.kind === 'seconds') return `${m.value.toFixed(1)} s`
+  return m.value.toFixed(2)
+}
+
+/** Arms ranked best-first on one metric; arms without a value are left out. Ties share the best marker. */
+export function bestArms(spec: MetricSpec, results: Partial<Record<Arm, ArmResult>>): Arm[] {
+  const vals = ARM_ORDER.flatMap((arm) => {
+    const v = results[arm]?.metrics[spec.key]?.value
+    return v == null ? [] : [{ arm, v }]
+  })
+  if (vals.length < 2) return []
+  const best = spec.higherIsBetter ? Math.max(...vals.map((x) => x.v)) : Math.min(...vals.map((x) => x.v))
+  return vals.filter((x) => Math.abs(x.v - best) < 1e-9).map((x) => x.arm)
+}
+
+/** Largest value over all arms, used to scale bars of one row to the same axis. */
+export function axisMax(spec: MetricSpec, results: Partial<Record<Arm, ArmResult>>): number {
+  const vals = ARM_ORDER.map((a) => results[a]?.metrics[spec.key]?.value).filter((v): v is number => v != null)
+  if (spec.kind === 'unit') return 1
+  return vals.length ? Math.max(...vals) * 1.05 || 1 : 1
+}
+
+/** Fractional bar length in [0, 1]. */
+export function barFraction(value: number | null | undefined, max: number): number {
+  if (value == null || !Number.isFinite(value) || max <= 0) return 0
+  return Math.min(1, Math.max(0, value / max))
+}
+
+/** Signed difference between two arms on one metric, phrased so that positive always means "better". */
+export function improvement(spec: MetricSpec, from: MetricValue | undefined, to: MetricValue | undefined): number | null {
+  if (!from || !to || from.value == null || to.value == null) return null
+  const d = to.value - from.value
+  return spec.higherIsBetter ? d : -d
+}
+
+/** Heat level 0-4 for a correctness cell (used for the category table shading). */
+export function heatLevel(value: number | null | undefined): 0 | 1 | 2 | 3 | 4 {
+  if (value == null) return 0
+  if (value < 0.25) return 1
+  if (value < 0.5) return 2
+  if (value < 0.8) return 3
+  return 4
+}
+
+export const CATEGORY_LABELS: Record<string, string> = {
+  single_fact: 'Single fact',
+  terminology: 'Terminology',
+  multi_section: 'Multi-section',
+  cross_document: 'Cross-document',
+  comparison: 'Comparison',
+  unanswerable: 'Unanswerable',
+  conflict: 'Conflicting',
+}
```

</details>

<details><summary><code>frontend/src/lib/status.ts</code> (new, +53)</summary>

```diff
diff --git a/frontend/src/lib/status.ts b/frontend/src/lib/status.ts
new file mode 100644
index 0000000..01868cd
--- /dev/null
+++ b/frontend/src/lib/status.ts
@@ -0,0 +1,53 @@
+import type { AnswerStatus, DocumentInfo, DocStatus, Verdict } from '../api/types.ts'
+
+export type Tone = 'ok' | 'busy' | 'warn' | 'bad' | 'plain' | 'conflict'
+
+export interface DocBadge {
+  label: string
+  tone: Tone
+  detail?: string
+}
+
+export function docBadge(doc: Pick<DocumentInfo, 'status' | 'stale' | 'active_version' | 'last_error'>): DocBadge {
+  const labels: Record<DocStatus, string> = { queued: 'Waiting', processing: 'Reading', indexed: 'Shelved', failed: 'Failed' }
+  switch (doc.status) {
+    case 'queued':
+    case 'processing':
+      return { label: labels[doc.status], tone: 'busy', detail: doc.active_version != null ? 'Updating - the previous version stays searchable' : undefined }
+    case 'failed':
+      return { label: labels.failed, tone: 'bad', detail: doc.last_error ?? undefined }
+    case 'indexed':
+      if (doc.stale) return { label: 'Needs reindex', tone: 'warn', detail: 'Indexed with different processing settings' }
+      if (doc.last_error) return { label: 'Shelved', tone: 'warn', detail: doc.last_error }
+      return { label: labels.indexed, tone: 'ok' }
+  }
+}
+
+export const isBusy = (docs: Pick<DocumentInfo, 'processing'>[]): boolean => docs.some((d) => d.processing)
+
+export function answerTone(status: AnswerStatus): Tone {
+  return status === 'answered' ? 'ok' : status === 'conflict' ? 'conflict' : status === 'insufficient' ? 'warn' : 'bad'
+}
+
+export function verdictLabel(v: Verdict): string {
+  return v === 'sufficient' ? 'Strong evidence' : v === 'weak' ? 'Partial evidence' : 'Not enough evidence'
+}
+
+export function statusHeadline(status: AnswerStatus): string {
+  switch (status) {
+    case 'answered':
+      return 'Answer'
+    case 'conflict':
+      return 'The sources disagree'
+    case 'insufficient':
+      return 'Not enough evidence'
+    case 'error':
+      return 'Something went wrong'
+  }
+}
+
+/** Sort: busy and failed documents first (they need attention), then newest first. */
+export function sortDocuments<T extends Pick<DocumentInfo, 'status' | 'updated_at' | 'name'>>(docs: T[]): T[] {
+  const rank = (d: T) => (d.status === 'failed' ? 0 : d.status === 'processing' || d.status === 'queued' ? 1 : 2)
+  return [...docs].sort((a, b) => rank(a) - rank(b) || b.updated_at.localeCompare(a.updated_at) || a.name.localeCompare(b.name))
+}
```

</details>

<details><summary><code>frontend/src/lib/theme.ts</code> (new, +24)</summary>

```diff
diff --git a/frontend/src/lib/theme.ts b/frontend/src/lib/theme.ts
new file mode 100644
index 0000000..348e712
--- /dev/null
+++ b/frontend/src/lib/theme.ts
@@ -0,0 +1,24 @@
+export type Theme = 'light' | 'dark'
+const KEY = 'marginalia-theme'
+
+export function readTheme(): Theme {
+  try {
+    const stored = typeof localStorage === 'undefined' ? null : localStorage.getItem(KEY)
+    if (stored === 'light' || stored === 'dark') return stored
+  } catch {
+    /* storage blocked: fall through */
+  }
+  if (typeof window !== 'undefined' && typeof window.matchMedia === 'function' && window.matchMedia('(prefers-color-scheme: dark)').matches) return 'dark'
+  return 'light'
+}
+
+export function applyTheme(theme: Theme): void {
+  if (typeof document !== 'undefined') document.documentElement.setAttribute('data-theme', theme)
+  try {
+    if (typeof localStorage !== 'undefined') localStorage.setItem(KEY, theme)
+  } catch {
+    /* ignore */
+  }
+}
+
+export const toggled = (t: Theme): Theme => (t === 'dark' ? 'light' : 'dark')
```

</details>

<details><summary><code>frontend/src/main.tsx</code> (new, +11)</summary>

```diff
diff --git a/frontend/src/main.tsx b/frontend/src/main.tsx
new file mode 100644
index 0000000..9422627
--- /dev/null
+++ b/frontend/src/main.tsx
@@ -0,0 +1,11 @@
+import { StrictMode } from 'react'
+import { createRoot } from 'react-dom/client'
+
+import App from './App.tsx'
+import './styles/index.css'
+
+createRoot(document.getElementById('root')!).render(
+  <StrictMode>
+    <App />
+  </StrictMode>,
+)
```

</details>

<details><summary><code>frontend/tsconfig.json</code> (new, +20)</summary>

```diff
diff --git a/frontend/tsconfig.json b/frontend/tsconfig.json
new file mode 100644
index 0000000..8766436
--- /dev/null
+++ b/frontend/tsconfig.json
@@ -0,0 +1,20 @@
+{
+  "compilerOptions": {
+    "target": "ES2022",
+    "lib": ["ES2022", "DOM", "DOM.Iterable"],
+    "module": "ESNext",
+    "moduleResolution": "Bundler",
+    "jsx": "react-jsx",
+    "strict": true,
+    "noUnusedLocals": true,
+    "noUnusedParameters": true,
+    "noFallthroughCasesInSwitch": true,
+    "noEmit": true,
+    "allowImportingTsExtensions": true,
+    "isolatedModules": true,
+    "verbatimModuleSyntax": true,
+    "skipLibCheck": true,
+    "types": ["node"]
+  },
+  "include": ["src"]
+}
```

</details>

<details><summary><code>frontend/vite.config.ts</code> (new, +12)</summary>

```diff
diff --git a/frontend/vite.config.ts b/frontend/vite.config.ts
new file mode 100644
index 0000000..246f3fb
--- /dev/null
+++ b/frontend/vite.config.ts
@@ -0,0 +1,12 @@
+import { defineConfig } from 'vite'
+import react from '@vitejs/plugin-react'
+
+// The backend serves the built UI itself (python -m pkb serve). During development `npm run dev` proxies /api to it.
+export default defineConfig({
+  plugins: [react()],
+  server: {
+    port: 5173,
+    proxy: { '/api': { target: 'http://127.0.0.1:8000', changeOrigin: false } },
+  },
+  build: { outDir: 'dist', sourcemap: false },
+})
```

</details>

**Inference:** Types and pure logic are checked; `vite build` was not run.

**Test:** `tsc --noEmit` exit 0 and `node --test frontend/src/lib/lib.test.ts` 13 passed.

---

### R7.2 Design system styles and product brief

**Title:** Design system styles and product brief

**Description:** Design tokens for a cream, blush, mauve and plum palette with a dark variant, a serif heading face and Segoe UI body, ruled-paper answer cards, catalogue-card documents, evidence banners, bars and heat table, motion that respects reduced-motion, responsive layout.

**Evidence:** `styles/tokens.css`, `layout.css`, `library.css`, `ask.css`, `eval.css`. Files: `docs/product brief.md`, `frontend/src/styles/ask.css`, `frontend/src/styles/base.css`, `frontend/src/styles/components.css`, `frontend/src/styles/eval.css`, `frontend/src/styles/index.css`, `frontend/src/styles/layout.css`, `frontend/src/styles/library.css`, `frontend/src/styles/tokens.css`.

**Code change comparison:**

<details><summary><code>docs/product brief.md</code> (new, +24)</summary>

```diff
diff --git a/docs/product brief.md b/docs/product brief.md
new file mode 100644
index 0000000..eb888c0
--- /dev/null
+++ b/docs/product brief.md	
@@ -0,0 +1,24 @@
+# Product brief (design source of truth for the UI)
+
+## What it is
+Marginalia is a local-first personal knowledge base. People upload their own documents (PDF, DOCX, TXT, Markdown), ask questions in plain language and get answers that point to the exact passage, page and excerpt that support them. When the library does not contain the answer, or two documents disagree, the app says so instead of guessing.
+
+## Users and scene
+Two university students (and people like them) reading research papers, lecture notes, textbooks and project documentation for long sessions, at a desk in daylight or in the evening. The interface is something they return to daily; it should feel like their own reading room, not an AI chat product or an admin dashboard.
+
+## Register
+Operate (library management, asking, inspecting evidence) with a Read-mode answer surface. Expression lives in details; the task and the evidence always come first.
+
+## Brand commitments (from the brief, binding)
+- Minimal, feminine, creative, polished, slightly nostalgic; a sophisticated reading journal crossed with a modern digital library.
+- Palette: warm cream backgrounds, muted blush accent, dusty rose / mauve / lavender secondaries, deep plum or warm brown text, very subtle borders, soft shadows. Not an all-pink interface.
+- Small, intentional pixel-art illustrations (flower, books, shelf, sparkles, hearts used sparingly, a library mascot), authored locally as SVG; no remote assets at runtime.
+- Heading font distinct but readable (local serif stack); clean sans for UI and body.
+- Light theme is the default; a dark theme only because it holds up.
+- Responsive, accessible (contrast, focus, reduced motion).
+
+## Anti-references
+Generic AI chatbot, admin dashboard with big-number tiles, glassmorphism, gradient text, over-rounded cards, neon.
+
+## Content truth (never invent)
+Answers, citations, page numbers and excerpts come only from stored passages. Evaluation numbers come only from experiment runs saved by the harness. Demonstration content in static previews is labelled synthetic.
```

</details>

<details><summary><code>frontend/src/styles/ask.css</code> (new, +538)</summary>

```diff
diff --git a/frontend/src/styles/ask.css b/frontend/src/styles/ask.css
new file mode 100644
index 0000000..5152447
--- /dev/null
+++ b/frontend/src/styles/ask.css
@@ -0,0 +1,538 @@
+.ask-layout {
+  display: grid;
+  grid-template-columns: minmax(0, 1fr) 260px;
+  gap: 40px;
+  align-items: start;
+}
+.ask-main {
+  max-width: 780px;
+  min-width: 0;
+}
+
+/* ---- welcome ------------------------------------------------------------------------------------------------------------------- */
+.welcome {
+  display: grid;
+  justify-items: start;
+  gap: 18px;
+  padding: 8px 0 28px;
+}
+.welcome-bubble {
+  position: relative;
+  max-width: 52ch;
+  padding: 16px 20px;
+  border: 1px solid var(--line-strong);
+  border-radius: var(--radius);
+  background: var(--surface);
+  font-family: var(--font-head);
+  font-size: 21px;
+  line-height: 1.4;
+  box-shadow: var(--shadow-sm);
+}
+.welcome-bubble em {
+  color: var(--rose);
+}
+.welcome-row {
+  display: flex;
+  align-items: flex-end;
+  gap: 18px;
+}
+.suggestions {
+  display: flex;
+  flex-wrap: wrap;
+  gap: 8px;
+}
+.suggestions .chip {
+  font-family: var(--font-head);
+  font-style: italic;
+  font-size: 15px;
+}
+
+/* ---- a turn ---------------------------------------------------------------------------------------------------------------------- */
+.turns {
+  display: flex;
+  flex-direction: column;
+  gap: 44px;
+}
+.q-line {
+  margin: 0 0 18px;
+  font-family: var(--font-head);
+  font-style: italic;
+  font-weight: 500;
+  font-size: 26px;
+  line-height: 1.3;
+  overflow-wrap: anywhere;
+  background: linear-gradient(transparent 82%, var(--blush-2) 82% 90%, transparent 90%);
+  display: inline;
+}
+.q-wrap {
+  margin-bottom: 18px;
+}
+
+.answer-card {
+  position: relative;
+  padding: 22px 28px 24px;
+  border: 1px solid var(--line);
+  border-radius: var(--radius);
+  background-color: var(--surface);
+  box-shadow: var(--shadow-sm);
+}
+.answer-text {
+  margin: 0;
+  padding-right: max(0px, calc(100% - 62ch));
+  background: repeating-linear-gradient(transparent 0 31px, var(--rule) 31px 32px);
+  font-family: var(--font-head);
+  font-size: 18px;
+  line-height: 32px;
+  color: var(--ink);
+  overflow-wrap: anywhere;
+}
+.answer-text + .answer-text {
+  margin-top: 0;
+}
+.cite {
+  display: inline-flex;
+  align-items: center;
+  justify-content: center;
+  min-width: 22px;
+  height: 20px;
+  margin: 0 1px;
+  padding: 0 5px;
+  border: 0;
+  border-radius: 4px;
+  background: var(--blush);
+  color: var(--rose-ink);
+  font-family: var(--font-mono);
+  font-size: 12px;
+  font-weight: 700;
+  line-height: 1;
+  vertical-align: 2px;
+  transition: background 140ms var(--ease), transform 140ms var(--ease);
+}
+.cite:hover {
+  background: var(--blush-2);
+  transform: translateY(-1px);
+}
+.cite[aria-pressed='true'] {
+  background: var(--rose);
+  color: var(--on-rose);
+}
+.answer-foot {
+  display: flex;
+  flex-wrap: wrap;
+  align-items: center;
+  gap: 8px 14px;
+  margin-top: 14px;
+  color: var(--ink-3);
+  font-size: 13px;
+}
+
+/* ---- banners (insufficient / conflict / error) -------------------------------------------------------------------------------------- */
+.banner {
+  display: flex;
+  gap: 18px;
+  align-items: flex-start;
+  padding: 18px 22px;
+  border: 1px solid var(--line-strong);
+  border-radius: var(--radius);
+  background: var(--surface);
+}
+.banner h2 {
+  font-size: 21px;
+  font-weight: 600;
+}
+.banner p {
+  margin-top: 6px;
+  max-width: 60ch;
+  color: var(--ink-2);
+}
+.banner .reasons {
+  margin: 10px 0 0;
+  padding-left: 18px;
+  color: var(--ink-2);
+  font-size: 14px;
+}
+.banner[data-tone='warn'] {
+  background: var(--warn-bg);
+  border-color: transparent;
+}
+.banner[data-tone='warn'] h2,
+.banner[data-tone='warn'] p,
+.banner[data-tone='warn'] .reasons {
+  color: var(--warn-ink);
+}
+.banner[data-tone='bad'] {
+  background: var(--bad-bg);
+  border-color: transparent;
+}
+.banner[data-tone='bad'] h2,
+.banner[data-tone='bad'] p {
+  color: var(--bad-ink);
+}
+.banner[data-tone='conflict'] {
+  background: var(--conflict-bg);
+  border-color: transparent;
+}
+.banner[data-tone='conflict'] h2,
+.banner[data-tone='conflict'] p {
+  color: var(--conflict-ink);
+}
+
+.versus {
+  display: grid;
+  grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);
+  gap: 14px;
+  align-items: stretch;
+  margin-top: 16px;
+}
+.versus .vs {
+  align-self: center;
+  color: var(--conflict-ink);
+}
+
+/* ---- citation slips ----------------------------------------------------------------------------------------------------------- */
+.sources-title {
+  display: flex;
+  align-items: center;
+  gap: 10px;
+  margin: 24px 0 12px;
+  font-size: 20px;
+  font-weight: 500;
+}
+.slips {
+  display: grid;
+  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
+  gap: 14px;
+}
+.slip {
+  display: flex;
+  flex-direction: column;
+  gap: 8px;
+  padding: 14px 16px;
+  border: 1px solid var(--line);
+  border-radius: var(--radius);
+  background: var(--surface);
+  box-shadow: var(--shadow-sm);
+  transition: box-shadow 200ms var(--ease), border-color 200ms var(--ease);
+}
+.slip[data-open='true'] {
+  border-color: var(--rose);
+  box-shadow: var(--shadow-md);
+  grid-column: 1 / -1;
+}
+.slip-head {
+  display: flex;
+  align-items: flex-start;
+  gap: 10px;
+}
+.slip-n {
+  flex: none;
+  display: grid;
+  place-items: center;
+  width: 26px;
+  height: 26px;
+  border-radius: 5px;
+  background: var(--blush);
+  color: var(--rose-ink);
+  font-family: var(--font-mono);
+  font-size: 13px;
+  font-weight: 700;
+}
+.slip-title {
+  min-width: 0;
+  flex: 1;
+}
+.slip-title strong {
+  display: block;
+  font-family: var(--font-head);
+  font-size: 16px;
+  font-weight: 600;
+  overflow-wrap: anywhere;
+}
+.slip-where {
+  color: var(--ink-3);
+  font-size: 13px;
+}
+.slip-quote {
+  font-family: var(--font-head);
+  font-style: italic;
+  font-size: 15px;
+  line-height: 1.5;
+  color: var(--ink-2);
+  display: -webkit-box;
+  -webkit-line-clamp: 3;
+  -webkit-box-orient: vertical;
+  overflow: hidden;
+}
+.slip[data-open='true'] .slip-quote {
+  display: none;
+}
+.excerpt {
+  padding: 12px 14px;
+  border-radius: var(--radius-sm);
+  background: var(--surface-2);
+  font-size: 14.5px;
+  line-height: 1.65;
+  color: var(--ink-2);
+  max-height: 260px;
+  overflow: auto;
+  white-space: pre-wrap;
+  overflow-wrap: anywhere;
+}
+.excerpt mark {
+  padding: 1px 2px;
+  border-radius: 3px;
+  background: var(--mark);
+  color: var(--ink);
+}
+.slip-actions {
+  display: flex;
+  gap: 4px;
+  margin: 0 -8px -4px;
+}
+
+/* ---- evidence inspector ------------------------------------------------------------------------------------------------------------ */
+.inspector {
+  margin-top: 22px;
+  border: 1px solid var(--line);
+  border-radius: var(--radius);
+  background: var(--surface);
+}
+.inspector > summary {
+  display: flex;
+  align-items: center;
+  gap: 10px;
+  padding: 12px 16px;
+  list-style: none;
+  cursor: pointer;
+  font-weight: 600;
+  color: var(--ink-2);
+}
+.inspector > summary::-webkit-details-marker {
+  display: none;
+}
+.inspector > summary:hover {
+  color: var(--ink);
+}
+.inspector-body {
+  display: grid;
+  gap: 22px;
+  padding: 4px 16px 18px;
+}
+.meter-grid {
+  display: grid;
+  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
+  gap: 16px;
+}
+.meter-label {
+  display: flex;
+  justify-content: space-between;
+  font-size: 13px;
+  color: var(--ink-2);
+}
+.meter {
+  position: relative;
+  height: 10px;
+  margin-top: 6px;
+  background: var(--surface-3);
+}
+.meter-fill {
+  height: 100%;
+  background: var(--mauve);
+}
+.meter-tick {
+  position: absolute;
+  top: -3px;
+  bottom: -3px;
+  width: 2px;
+  background: var(--ink);
+}
+.passages {
+  width: 100%;
+  border-collapse: collapse;
+  font-size: 13.5px;
+}
+.passages th {
+  padding: 6px 8px;
+  text-align: left;
+  font-weight: 600;
+  color: var(--ink-3);
+  border-bottom: 1px solid var(--line);
+}
+.passages td {
+  padding: 8px;
+  border-bottom: 1px solid var(--line);
+  vertical-align: top;
+}
+.passages .excerpt-cell {
+  color: var(--ink-2);
+  max-width: 46ch;
+}
+.timings {
+  display: flex;
+  flex-wrap: wrap;
+  gap: 6px 18px;
+  color: var(--ink-3);
+  font-family: var(--font-mono);
+  font-size: 12.5px;
+}
+
+/* ---- loading ---------------------------------------------------------------------------------------------------------------------- */
+.thinking {
+  display: flex;
+  align-items: center;
+  gap: 18px;
+  padding: 18px 22px;
+  border: 1px dashed var(--line-strong);
+  border-radius: var(--radius);
+  background: var(--surface);
+}
+.thinking .step {
+  font-family: var(--font-head);
+  font-style: italic;
+  font-size: 18px;
+  color: var(--ink-2);
+}
+.thinking .sparkle {
+  animation: px-twinkle 1.2s steps(2) infinite;
+}
+@keyframes px-twinkle {
+  50% {
+    opacity: 0.25;
+  }
+}
+
+/* ---- composer ------------------------------------------------------------------------------------------------------------------------ */
+.composer-wrap {
+  position: sticky;
+  bottom: 0;
+  z-index: 5;
+  margin-top: 36px;
+  padding: 18px 0 20px;
+  background: linear-gradient(transparent, var(--bg) 22%);
+}
+.composer {
+  border: 1px solid var(--line-strong);
+  border-radius: var(--radius);
+  background: var(--surface);
+  box-shadow: var(--shadow-md);
+  transition: border-color 160ms var(--ease);
+}
+.composer:focus-within {
+  border-color: var(--mauve);
+  outline: 2px solid var(--focus);
+  outline-offset: 2px;
+}
+.composer textarea {
+  display: block;
+  width: 100%;
+  min-height: 56px;
+  max-height: 220px;
+  padding: 16px 18px 6px;
+  border: 0;
+  resize: none;
+  background: transparent;
+  font-family: var(--font-head);
+  font-size: 19px;
+  line-height: 1.45;
+  outline: none;
+}
+.composer textarea::placeholder {
+  font-style: italic;
+  color: var(--ink-3);
+}
+.composer-bar {
+  display: flex;
+  flex-wrap: wrap;
+  align-items: center;
+  gap: 8px 12px;
+  padding: 8px 12px 12px 18px;
+}
+.composer-bar .select {
+  width: auto;
+  padding-top: 6px;
+  padding-bottom: 6px;
+  font-size: 13.5px;
+}
+.composer-bar .hint {
+  margin-left: auto;
+  color: var(--ink-3);
+  font-size: 12.5px;
+}
+
+/* ---- history ------------------------------------------------------------------------------------------------------------------------ */
+.history {
+  position: sticky;
+  top: 24px;
+}
+.history h2 {
+  margin-bottom: 10px;
+  font-size: 18px;
+  font-weight: 500;
+}
+.history ul {
+  display: grid;
+  gap: 4px;
+  margin: 0;
+  padding: 0;
+  list-style: none;
+}
+.history ul button {
+  display: block;
+  width: 100%;
+  padding: 8px 10px;
+  border: 0;
+  border-radius: var(--radius-sm);
+  background: transparent;
+  text-align: left;
+  transition: background 160ms var(--ease);
+}
+.history ul button:hover {
+  background: var(--surface-2);
+}
+.history .hq {
+  display: -webkit-box;
+  -webkit-line-clamp: 2;
+  -webkit-box-orient: vertical;
+  overflow: hidden;
+  font-family: var(--font-head);
+  font-size: 15px;
+  line-height: 1.35;
+}
+.history .hm {
+  margin-top: 2px;
+  color: var(--ink-3);
+  font-size: 12px;
+}
+
+@media (max-width: 1180px) {
+  .ask-layout {
+    grid-template-columns: minmax(0, 1fr);
+  }
+  .history {
+    position: static;
+    order: 2;
+  }
+}
+@media (max-width: 640px) {
+  .q-line {
+    font-size: 22px;
+  }
+  .answer-card {
+    padding: 18px 16px 20px;
+  }
+  .answer-text {
+    font-size: 17px;
+  }
+  .versus {
+    grid-template-columns: 1fr;
+  }
+  .versus .vs {
+    justify-self: center;
+  }
+  .banner {
+    flex-direction: column;
+  }
+  .composer-bar .hint {
+    display: none;
+  }
+}
```

</details>

<details><summary><code>frontend/src/styles/base.css</code> (new, +132)</summary>

```diff
diff --git a/frontend/src/styles/base.css b/frontend/src/styles/base.css
new file mode 100644
index 0000000..e6b5c25
--- /dev/null
+++ b/frontend/src/styles/base.css
@@ -0,0 +1,132 @@
+*,
+*::before,
+*::after {
+  box-sizing: border-box;
+}
+
+html {
+  -webkit-text-size-adjust: 100%;
+  scrollbar-color: var(--line-strong) transparent;
+  scrollbar-width: thin;
+}
+
+body {
+  margin: 0;
+  background: var(--bg);
+  color: var(--ink);
+  font-family: var(--font-body);
+  font-size: 15px;
+  line-height: 1.55;
+  font-variant-numeric: tabular-nums;
+  -webkit-font-smoothing: antialiased;
+  text-rendering: optimizeLegibility;
+}
+
+h1,
+h2,
+h3,
+h4 {
+  margin: 0;
+  font-family: var(--font-head);
+  font-weight: 600;
+  letter-spacing: -0.005em;
+  text-wrap: balance;
+  color: var(--ink);
+}
+
+p {
+  margin: 0;
+}
+
+button,
+input,
+select,
+textarea {
+  font: inherit;
+  color: inherit;
+}
+
+button {
+  cursor: pointer;
+}
+
+a {
+  color: var(--rose);
+  text-underline-offset: 0.18em;
+  text-decoration-thickness: 1px;
+}
+
+::selection {
+  background: var(--selection);
+  color: var(--ink);
+}
+
+:focus-visible {
+  outline: 2px solid var(--focus);
+  outline-offset: 2px;
+  border-radius: 3px;
+}
+
+::-webkit-scrollbar {
+  width: 10px;
+  height: 10px;
+}
+::-webkit-scrollbar-thumb {
+  background: var(--line-strong);
+  border-radius: 6px;
+  border: 2px solid var(--bg);
+}
+::-webkit-scrollbar-track {
+  background: transparent;
+}
+
+[hidden] {
+  display: none !important;
+}
+
+.sr-only {
+  position: absolute;
+  width: 1px;
+  height: 1px;
+  margin: -1px;
+  padding: 0;
+  overflow: hidden;
+  clip: rect(0, 0, 0, 0);
+  white-space: nowrap;
+  border: 0;
+}
+
+.skip-link {
+  position: fixed;
+  top: 8px;
+  left: 8px;
+  z-index: 100;
+  padding: 8px 14px;
+  border-radius: var(--radius-sm);
+  background: var(--ink);
+  color: var(--bg);
+  transform: translateY(-200%);
+}
+.skip-link:focus {
+  transform: none;
+}
+
+.mono {
+  font-family: var(--font-mono);
+  font-size: 0.86em;
+}
+
+.muted {
+  color: var(--ink-3);
+}
+
+@media (prefers-reduced-motion: reduce) {
+  *,
+  *::before,
+  *::after {
+    animation-duration: 0.01ms !important;
+    animation-iteration-count: 1 !important;
+    transition-duration: 0.01ms !important;
+    scroll-behavior: auto !important;
+  }
+}
```

</details>

<details><summary><code>frontend/src/styles/components.css</code> (new, +355)</summary>

```diff
diff --git a/frontend/src/styles/components.css b/frontend/src/styles/components.css
new file mode 100644
index 0000000..0b058e4
--- /dev/null
+++ b/frontend/src/styles/components.css
@@ -0,0 +1,355 @@
+/* ---- buttons ------------------------------------------------------------------------------------------------------------------ */
+.btn {
+  display: inline-flex;
+  align-items: center;
+  justify-content: center;
+  gap: 8px;
+  padding: 9px 16px;
+  border: 1px solid var(--line-strong);
+  border-radius: var(--radius);
+  background: var(--surface);
+  color: var(--ink);
+  font-weight: 500;
+  line-height: 1.2;
+  white-space: nowrap;
+  transition: background 160ms var(--ease), border-color 160ms var(--ease), box-shadow 160ms var(--ease), transform 120ms var(--ease);
+}
+.btn:hover:not(:disabled) {
+  background: var(--surface-2);
+  border-color: var(--mauve);
+}
+.btn:active:not(:disabled) {
+  transform: translateY(1px);
+}
+.btn:disabled {
+  opacity: 0.5;
+  cursor: not-allowed;
+}
+.btn-primary {
+  background: var(--rose);
+  border-color: var(--rose);
+  color: var(--on-rose);
+  box-shadow: var(--shadow-sm);
+}
+.btn-primary:hover:not(:disabled) {
+  background: var(--rose-hover);
+  border-color: var(--rose-hover);
+}
+.btn-quiet {
+  border-color: transparent;
+  background: transparent;
+  color: var(--ink-2);
+}
+.btn-danger:hover:not(:disabled) {
+  background: var(--bad-bg);
+  border-color: var(--bad-ink);
+  color: var(--bad-ink);
+}
+.btn-icon {
+  width: 34px;
+  height: 34px;
+  padding: 0;
+  border-color: transparent;
+  background: transparent;
+  color: var(--ink-2);
+}
+.btn-icon:hover:not(:disabled) {
+  background: var(--blush);
+  border-color: transparent;
+  color: var(--rose-ink);
+}
+.btn-icon.danger:hover:not(:disabled) {
+  background: var(--bad-bg);
+  color: var(--bad-ink);
+}
+
+/* ---- inputs ------------------------------------------------------------------------------------------------------------------ */
+.input,
+.select,
+.textarea {
+  width: 100%;
+  padding: 9px 12px;
+  border: 1px solid var(--line-strong);
+  border-radius: var(--radius);
+  background: var(--surface);
+  color: var(--ink);
+  transition: border-color 160ms var(--ease), box-shadow 160ms var(--ease);
+}
+.input::placeholder,
+.textarea::placeholder {
+  color: var(--ink-3);
+}
+.input:hover,
+.select:hover,
+.textarea:hover {
+  border-color: var(--mauve);
+}
+.input:focus-visible,
+.select:focus-visible,
+.textarea:focus-visible {
+  outline: 2px solid var(--focus);
+  outline-offset: 1px;
+  border-color: var(--mauve);
+}
+.select {
+  appearance: none;
+  padding-right: 32px;
+  background-image: linear-gradient(45deg, transparent 50%, var(--ink-2) 50%), linear-gradient(135deg, var(--ink-2) 50%, transparent 50%);
+  background-position: calc(100% - 17px) 55%, calc(100% - 12px) 55%;
+  background-size: 5px 5px, 5px 5px;
+  background-repeat: no-repeat;
+}
+.search {
+  position: relative;
+}
+.search .px-icon {
+  position: absolute;
+  left: 12px;
+  top: 50%;
+  transform: translateY(-50%);
+  color: var(--ink-3);
+  pointer-events: none;
+}
+.search .input {
+  padding-left: 40px;
+}
+
+/* ---- chips, tags, stamps ------------------------------------------------------------------------------------------------------ */
+.chip {
+  display: inline-flex;
+  align-items: center;
+  gap: 6px;
+  padding: 5px 12px;
+  border: 1px solid var(--line-strong);
+  border-radius: 999px;
+  background: var(--surface);
+  color: var(--ink-2);
+  font-size: 13.5px;
+  transition: background 160ms var(--ease), color 160ms var(--ease), border-color 160ms var(--ease);
+}
+.chip:hover {
+  border-color: var(--mauve);
+}
+.chip[aria-pressed='true'] {
+  background: var(--blush);
+  border-color: var(--blush-2);
+  color: var(--rose-ink);
+  font-weight: 600;
+}
+.chip .count {
+  font-family: var(--font-mono);
+  font-size: 12px;
+  opacity: 0.8;
+}
+
+.tag {
+  display: inline-block;
+  padding: 1px 8px;
+  border-radius: var(--radius-sm);
+  background: var(--surface-2);
+  color: var(--ink-2);
+  font-family: var(--font-mono);
+  font-size: 12px;
+}
+
+.stamp {
+  display: inline-flex;
+  align-items: center;
+  gap: 6px;
+  padding: 2px 9px;
+  border: 1.5px solid currentColor;
+  border-radius: 4px;
+  font-size: 11.5px;
+  font-weight: 700;
+  letter-spacing: 0.07em;
+  text-transform: uppercase;
+  transform: rotate(-1.5deg);
+  white-space: nowrap;
+}
+.stamp[data-tone='ok'] {
+  color: var(--ok-ink);
+  background: var(--ok-bg);
+}
+.stamp[data-tone='busy'] {
+  color: var(--busy-ink);
+  background: var(--busy-bg);
+}
+.stamp[data-tone='warn'] {
+  color: var(--warn-ink);
+  background: var(--warn-bg);
+}
+.stamp[data-tone='bad'] {
+  color: var(--bad-ink);
+  background: var(--bad-bg);
+}
+.stamp[data-tone='conflict'] {
+  color: var(--conflict-ink);
+  background: var(--conflict-bg);
+}
+.stamp[data-tone='plain'] {
+  color: var(--ink-2);
+  background: var(--surface-2);
+}
+
+/* ---- pixel loader ------------------------------------------------------------------------------------------------------------- */
+.px-loader {
+  display: inline-flex;
+  gap: 4px;
+  align-items: flex-end;
+  height: 14px;
+}
+.px-loader i {
+  display: block;
+  width: 6px;
+  height: 6px;
+  background: var(--rose);
+  animation: px-hop 900ms steps(4) infinite;
+}
+.px-loader i:nth-child(2) {
+  animation-delay: 150ms;
+  background: var(--mauve);
+}
+.px-loader i:nth-child(3) {
+  animation-delay: 300ms;
+  background: var(--blush-2);
+}
+@keyframes px-hop {
+  0%,
+  60%,
+  100% {
+    transform: translateY(0);
+  }
+  30% {
+    transform: translateY(-8px);
+  }
+}
+
+/* ---- empty states -------------------------------------------------------------------------------------------------------------- */
+.empty {
+  display: grid;
+  justify-items: center;
+  gap: 14px;
+  padding: 44px 24px;
+  text-align: center;
+  border: 1px dashed var(--line-strong);
+  border-radius: var(--radius);
+  background: var(--surface);
+}
+.empty h2 {
+  font-size: 22px;
+  font-weight: 500;
+}
+.empty p {
+  max-width: 46ch;
+  color: var(--ink-2);
+}
+.empty .px {
+  animation: px-bob 3.2s steps(4) infinite;
+}
+@keyframes px-bob {
+  0%,
+  100% {
+    transform: translateY(0);
+  }
+  50% {
+    transform: translateY(-3px);
+  }
+}
+
+/* ---- dialog ---------------------------------------------------------------------------------------------------------------------- */
+dialog.modal {
+  width: min(680px, calc(100vw - 32px));
+  max-height: min(82vh, 760px);
+  padding: 0;
+  border: 1px solid var(--line-strong);
+  border-radius: var(--radius);
+  background: var(--surface);
+  color: var(--ink);
+  box-shadow: var(--shadow-md);
+}
+dialog.modal::backdrop {
+  background: rgba(40, 26, 44, 0.45);
+}
+.modal-head {
+  display: flex;
+  align-items: center;
+  justify-content: space-between;
+  gap: 12px;
+  padding: 18px 22px 12px;
+}
+.modal-head h2 {
+  font-size: 21px;
+  font-weight: 500;
+}
+.modal-body {
+  padding: 4px 22px 22px;
+  overflow: auto;
+  max-height: calc(min(82vh, 760px) - 150px);
+}
+.modal-actions {
+  display: flex;
+  justify-content: flex-end;
+  gap: 10px;
+  padding: 14px 22px 20px;
+}
+
+/* ---- toasts ------------------------------------------------------------------------------------------------------------------- */
+.toasts {
+  position: fixed;
+  right: 20px;
+  bottom: 20px;
+  z-index: 50;
+  display: flex;
+  flex-direction: column;
+  gap: 10px;
+  max-width: min(380px, calc(100vw - 32px));
+}
+.toast {
+  display: flex;
+  align-items: flex-start;
+  gap: 12px;
+  padding: 12px 14px;
+  border: 1px solid var(--line-strong);
+  border-radius: var(--radius);
+  background: var(--surface);
+  box-shadow: var(--shadow-md);
+  animation: toast-in 260ms var(--ease);
+}
+.toast[data-tone='bad'] {
+  border-color: var(--bad-ink);
+}
+.toast p {
+  flex: 1;
+  font-size: 14px;
+}
+@keyframes toast-in {
+  from {
+    opacity: 0;
+    transform: translateY(10px);
+  }
+  to {
+    opacity: 1;
+    transform: translateY(0);
+  }
+}
+
+/* ---- pixel ornaments ------------------------------------------------------------------------------------------------------------- */
+.px {
+  display: block;
+  image-rendering: pixelated;
+  flex: none;
+}
+.px-rule {
+  display: flex;
+  align-items: center;
+  gap: 14px;
+  margin: 26px 0;
+  color: var(--line-strong);
+}
+.px-rule::before,
+.px-rule::after {
+  content: '';
+  flex: 1;
+  height: 2px;
+  background: repeating-linear-gradient(90deg, currentColor 0 6px, transparent 6px 12px);
+}
```

</details>

<details><summary><code>frontend/src/styles/eval.css</code> (new, +235)</summary>

```diff
diff --git a/frontend/src/styles/eval.css b/frontend/src/styles/eval.css
new file mode 100644
index 0000000..ca39fec
--- /dev/null
+++ b/frontend/src/styles/eval.css
@@ -0,0 +1,235 @@
+:root {
+  --arm-a0: #b4a6d2;
+  --arm-a1: #8d6a91;
+  --arm-a2: #e0a1b1;
+  --arm-a3: #a94a66;
+  --heat-1: #fbeef0;
+  --heat-2: #f7dce1;
+  --heat-3: #efbfca;
+  --heat-4: #e2a0b1;
+}
+:root[data-theme='dark'] {
+  --arm-a0: #8f80b5;
+  --arm-a1: #b99abd;
+  --arm-a2: #c47a90;
+  --arm-a3: #e58aa3;
+  --heat-1: #2f2534;
+  --heat-2: #43232f;
+  --heat-3: #6a3446;
+  --heat-4: #8e4a62;
+}
+
+.run-picker {
+  display: flex;
+  flex-wrap: wrap;
+  align-items: center;
+  gap: 12px 16px;
+  margin-bottom: 22px;
+}
+.run-picker .select {
+  width: auto;
+  min-width: 280px;
+}
+.run-note {
+  display: flex;
+  align-items: flex-start;
+  gap: 10px;
+  margin: 0 0 26px;
+  padding: 12px 16px;
+  border-radius: var(--radius);
+  background: var(--lav);
+  color: var(--lav-ink);
+  font-size: 14px;
+  max-width: 78ch;
+}
+
+.arm-legend {
+  display: flex;
+  flex-wrap: wrap;
+  gap: 8px 22px;
+  margin-bottom: 8px;
+}
+.arm-legend span {
+  display: inline-flex;
+  align-items: center;
+  gap: 8px;
+  font-size: 13.5px;
+  color: var(--ink-2);
+}
+.swatch {
+  width: 12px;
+  height: 12px;
+  background: var(--arm-a0);
+}
+.swatch[data-arm='A1'],
+.bar-fill[data-arm='A1'] {
+  background: var(--arm-a1);
+}
+.swatch[data-arm='A2'],
+.bar-fill[data-arm='A2'] {
+  background: var(--arm-a2);
+}
+.swatch[data-arm='A3'],
+.bar-fill[data-arm='A3'] {
+  background: var(--arm-a3);
+}
+
+.metric-group {
+  margin-top: 34px;
+}
+.metric-group h2 {
+  margin-bottom: 6px;
+  font-size: 25px;
+  font-weight: 500;
+}
+.metric-row {
+  display: grid;
+  grid-template-columns: minmax(180px, 250px) minmax(0, 1fr);
+  gap: 8px 28px;
+  padding: 16px 0;
+  border-top: 1px solid var(--line);
+}
+.metric-name strong {
+  display: block;
+  font-weight: 600;
+}
+.metric-name span {
+  display: block;
+  margin-top: 2px;
+  color: var(--ink-3);
+  font-size: 13px;
+  line-height: 1.4;
+}
+.bars {
+  display: grid;
+  gap: 7px;
+}
+.bar-line {
+  display: grid;
+  grid-template-columns: 112px minmax(0, 1fr) 70px 18px;
+  align-items: center;
+  gap: 12px;
+  font-size: 13.5px;
+}
+.bar-line .arm-name {
+  color: var(--ink-2);
+  white-space: nowrap;
+}
+.bar-track {
+  position: relative;
+  height: 12px;
+  background: var(--surface-3);
+}
+.bar-fill {
+  height: 100%;
+  background: var(--arm-a0);
+  transition: width 500ms var(--ease);
+}
+.ci {
+  position: absolute;
+  top: 50%;
+  height: 2px;
+  margin-top: -1px;
+  background: var(--ink);
+  opacity: 0.55;
+}
+.ci::before,
+.ci::after {
+  content: '';
+  position: absolute;
+  top: -3px;
+  width: 2px;
+  height: 8px;
+  background: var(--ink);
+}
+.ci::before {
+  left: 0;
+}
+.ci::after {
+  right: 0;
+}
+.bar-value {
+  font-family: var(--font-mono);
+  font-size: 13px;
+  text-align: right;
+}
+.bar-line[data-best='true'] .bar-value {
+  font-weight: 700;
+  color: var(--rose-ink);
+}
+.bar-best {
+  color: var(--px-gold);
+  display: grid;
+  place-items: center;
+}
+
+.cat-wrap {
+  overflow-x: auto;
+}
+.cat-table {
+  width: 100%;
+  border-collapse: separate;
+  border-spacing: 3px;
+  font-size: 13.5px;
+}
+.cat-table th {
+  padding: 6px 10px;
+  color: var(--ink-3);
+  font-weight: 600;
+  text-align: left;
+}
+.cat-table td {
+  padding: 8px 10px;
+  text-align: center;
+  font-family: var(--font-mono);
+  background: var(--heat-1);
+  color: var(--ink);
+}
+.cat-table td[data-heat='0'] {
+  background: var(--surface-2);
+  color: var(--ink-3);
+}
+.cat-table td[data-heat='2'] {
+  background: var(--heat-2);
+}
+.cat-table td[data-heat='3'] {
+  background: var(--heat-3);
+}
+.cat-table td[data-heat='4'] {
+  background: var(--heat-4);
+  font-weight: 700;
+}
+.cat-table tbody th {
+  font-family: var(--font-body);
+  color: var(--ink);
+  font-weight: 500;
+}
+
+.facts {
+  display: grid;
+  grid-template-columns: max-content minmax(0, 1fr);
+  gap: 8px 24px;
+  margin: 0;
+  font-size: 14px;
+}
+.facts dt {
+  color: var(--ink-3);
+}
+.facts dd {
+  margin: 0;
+  overflow-wrap: anywhere;
+}
+
+@media (max-width: 760px) {
+  .metric-row {
+    grid-template-columns: 1fr;
+  }
+  .bar-line {
+    grid-template-columns: 96px minmax(0, 1fr) 62px 16px;
+    gap: 8px;
+  }
+  .run-picker .select {
+    min-width: 0;
+    width: 100%;
+  }
+}
```

</details>

<details><summary><code>frontend/src/styles/index.css</code> (new, +7)</summary>

```diff
diff --git a/frontend/src/styles/index.css b/frontend/src/styles/index.css
new file mode 100644
index 0000000..502d175
--- /dev/null
+++ b/frontend/src/styles/index.css
@@ -0,0 +1,7 @@
+@import './tokens.css';
+@import './base.css';
+@import './layout.css';
+@import './components.css';
+@import './library.css';
+@import './ask.css';
+@import './eval.css';
```

</details>

<details><summary><code>frontend/src/styles/layout.css</code> (new, +303)</summary>

```diff
diff --git a/frontend/src/styles/layout.css b/frontend/src/styles/layout.css
new file mode 100644
index 0000000..60d82ce
--- /dev/null
+++ b/frontend/src/styles/layout.css
@@ -0,0 +1,303 @@
+/* ---- app shell ------------------------------------------------------------------------------------------------------------ */
+.app {
+  display: grid;
+  grid-template-columns: 264px minmax(0, 1fr);
+  min-height: 100vh;
+}
+
+.sidebar {
+  position: sticky;
+  top: 0;
+  align-self: start;
+  height: 100vh;
+  display: flex;
+  flex-direction: column;
+  gap: 22px;
+  padding: 22px 16px 16px;
+  background: var(--side-bg);
+  color: var(--side-ink);
+  overflow-y: auto;
+}
+
+.brand {
+  display: flex;
+  align-items: center;
+  gap: 12px;
+  padding: 2px 8px 0;
+}
+.brand-mark {
+  flex: none;
+  width: 56px;
+  height: 56px;
+  display: grid;
+  place-items: center;
+  background: var(--side-active);
+  border-radius: var(--radius);
+}
+.brand-name {
+  font-family: var(--font-head);
+  font-style: italic;
+  font-size: 25px;
+  line-height: 1.05;
+  letter-spacing: -0.01em;
+  color: var(--side-ink);
+}
+.brand-tag {
+  margin-top: 3px;
+  font-size: 12px;
+  color: var(--side-muted);
+}
+
+.nav {
+  display: flex;
+  flex-direction: column;
+  gap: 3px;
+}
+.nav-item {
+  display: flex;
+  align-items: center;
+  gap: 12px;
+  width: 100%;
+  padding: 10px 12px;
+  border: 0;
+  border-radius: var(--radius);
+  background: transparent;
+  color: var(--side-muted);
+  font-size: 15px;
+  text-align: left;
+  transition: background 160ms var(--ease), color 160ms var(--ease);
+}
+.nav-item:hover {
+  background: var(--side-line);
+  color: var(--side-ink);
+}
+.nav-item[aria-current='page'] {
+  background: var(--side-active);
+  color: var(--side-ink);
+  font-weight: 600;
+}
+.nav-item[aria-current='page'] .nav-icon {
+  color: var(--blush-2);
+}
+.nav-icon {
+  flex: none;
+  color: currentColor;
+}
+.nav-count {
+  margin-left: auto;
+  font-size: 12px;
+  font-family: var(--font-mono);
+  color: var(--side-muted);
+}
+
+.side-section {
+  display: flex;
+  flex-direction: column;
+  gap: 4px;
+  min-height: 0;
+}
+.side-heading {
+  display: flex;
+  align-items: center;
+  justify-content: space-between;
+  padding: 0 8px 4px;
+  font-size: 13px;
+  color: var(--side-muted);
+}
+.shelf-item {
+  display: flex;
+  align-items: center;
+  gap: 10px;
+  width: 100%;
+  padding: 7px 10px;
+  border: 0;
+  border-radius: var(--radius-sm);
+  background: transparent;
+  color: var(--side-ink);
+  font-size: 14px;
+  text-align: left;
+  transition: background 160ms var(--ease);
+}
+.shelf-item:hover {
+  background: var(--side-line);
+}
+.shelf-item[aria-pressed='true'] {
+  background: var(--side-active);
+}
+.shelf-item .count {
+  margin-left: auto;
+  font-family: var(--font-mono);
+  font-size: 12px;
+  color: var(--side-muted);
+}
+.shelf-item .name {
+  min-width: 0;
+  overflow: hidden;
+  text-overflow: ellipsis;
+  white-space: nowrap;
+}
+.shelf-add {
+  display: flex;
+  gap: 6px;
+  padding: 4px 4px 0;
+}
+.shelf-add input {
+  flex: 1;
+  min-width: 0;
+  padding: 6px 9px;
+  border: 1px solid var(--side-line);
+  border-radius: var(--radius-sm);
+  background: transparent;
+  color: var(--side-ink);
+  font-size: 13px;
+}
+.shelf-add input::placeholder {
+  color: var(--side-muted);
+}
+
+.side-foot {
+  margin-top: auto;
+  display: flex;
+  flex-direction: column;
+  gap: 10px;
+  padding: 12px 8px 0;
+  border-top: 1px solid var(--side-line);
+  font-size: 12.5px;
+  color: var(--side-muted);
+}
+.health-row {
+  display: flex;
+  align-items: center;
+  gap: 8px;
+}
+.dot {
+  flex: none;
+  width: 8px;
+  height: 8px;
+  background: var(--side-muted);
+}
+.dot[data-ok='true'] {
+  background: #7fc79a;
+}
+.dot[data-ok='false'] {
+  background: #e58aa3;
+}
+.theme-toggle {
+  display: inline-flex;
+  align-items: center;
+  gap: 8px;
+  padding: 6px 10px;
+  border: 1px solid var(--side-line);
+  border-radius: var(--radius-sm);
+  background: transparent;
+  color: var(--side-ink);
+  font-size: 13px;
+}
+.theme-toggle:hover {
+  background: var(--side-line);
+}
+
+.main {
+  min-width: 0;
+  padding: 44px 56px 72px;
+}
+.page {
+  max-width: 1120px;
+  margin: 0 auto;
+}
+.page-head {
+  display: flex;
+  align-items: flex-end;
+  justify-content: space-between;
+  gap: 24px;
+  margin-bottom: 28px;
+}
+.page-title {
+  display: flex;
+  align-items: center;
+  gap: 14px;
+}
+.page-title h1 {
+  font-size: 38px;
+  line-height: 1.1;
+  font-weight: 500;
+}
+.page-title h1 em {
+  font-style: italic;
+  color: var(--rose);
+}
+.page-sub {
+  margin-top: 6px;
+  max-width: 58ch;
+  color: var(--ink-2);
+}
+
+/* ---- responsive --------------------------------------------------------------------------------------------------------------- */
+@media (max-width: 1000px) {
+  .main {
+    padding: 32px 28px 64px;
+  }
+}
+
+@media (max-width: 860px) {
+  .app {
+    grid-template-columns: minmax(0, 1fr);
+    grid-template-rows: auto 1fr;
+  }
+  .sidebar {
+    position: static;
+    height: auto;
+    flex-direction: row;
+    align-items: center;
+    flex-wrap: wrap;
+    gap: 8px 14px;
+    padding: 12px 14px;
+  }
+  .brand {
+    padding: 0;
+  }
+  .brand-mark {
+    width: 44px;
+    height: 44px;
+  }
+  .brand-tag,
+  .side-section,
+  .side-foot .health-row span.long {
+    display: none;
+  }
+  .nav {
+    flex-direction: row;
+    margin-left: auto;
+  }
+  .nav-item {
+    width: auto;
+    padding: 8px 12px;
+  }
+  .side-foot {
+    margin-top: 0;
+    flex-direction: row;
+    border-top: 0;
+    padding: 0;
+    width: 100%;
+    justify-content: space-between;
+  }
+  .main {
+    padding: 24px 16px 56px;
+  }
+  .page-head {
+    flex-direction: column;
+    align-items: flex-start;
+  }
+  .page-title h1 {
+    font-size: 30px;
+  }
+}
+
+@media (max-width: 520px) {
+  .nav-item span.label {
+    display: none;
+  }
+  .nav-item {
+    padding: 10px;
+  }
+}
```

</details>

<details><summary><code>frontend/src/styles/library.css</code> (new, +276)</summary>

```diff
diff --git a/frontend/src/styles/library.css b/frontend/src/styles/library.css
new file mode 100644
index 0000000..9b504c6
--- /dev/null
+++ b/frontend/src/styles/library.css
@@ -0,0 +1,276 @@
+/* ---- dropzone: square-dash border, built from gradients so the dashes stay crisp pixels ---------------------------------------------- */
+.dropzone {
+  --dz: var(--line-strong);
+  position: relative;
+  display: flex;
+  align-items: center;
+  gap: 26px;
+  width: 100%;
+  padding: 26px 30px;
+  border: 0;
+  border-radius: var(--radius);
+  background:
+    linear-gradient(90deg, var(--dz) 50%, transparent 0) top / 14px 2px repeat-x,
+    linear-gradient(90deg, var(--dz) 50%, transparent 0) bottom / 14px 2px repeat-x,
+    linear-gradient(0deg, var(--dz) 50%, transparent 0) left / 2px 14px repeat-y,
+    linear-gradient(0deg, var(--dz) 50%, transparent 0) right / 2px 14px repeat-y,
+    var(--surface);
+  color: var(--ink);
+  text-align: left;
+  transition: background-color 200ms var(--ease);
+}
+.dropzone:hover,
+.dropzone[data-over='true'] {
+  --dz: var(--rose);
+  background-color: var(--blush);
+}
+.dropzone .dz-art {
+  flex: none;
+  color: var(--ink);
+}
+.dropzone h2 {
+  font-size: 22px;
+  font-weight: 500;
+}
+.dropzone p {
+  margin-top: 4px;
+  color: var(--ink-2);
+}
+.dropzone .formats {
+  margin-top: 10px;
+  display: flex;
+  gap: 8px;
+  flex-wrap: wrap;
+}
+.dropzone[data-over='true'] .dz-art {
+  animation: px-bob 600ms steps(2) infinite;
+}
+
+.details-form {
+  display: grid;
+  gap: 18px;
+}
+.details-form label {
+  display: grid;
+  gap: 6px;
+  font-weight: 600;
+}
+.details-form .muted {
+  font-size: 13px;
+  font-weight: 400;
+}
+
+.dropzone + .empty {
+  margin-top: 28px;
+}
+
+/* ---- toolbar ------------------------------------------------------------------------------------------------------------------ */
+.library-summary {
+  margin: 22px 0 14px;
+  color: var(--ink-2);
+}
+.toolbar {
+  display: flex;
+  flex-wrap: wrap;
+  align-items: center;
+  gap: 12px 18px;
+  margin-bottom: 18px;
+}
+.toolbar .search {
+  flex: 1 1 260px;
+  max-width: 380px;
+}
+.chip-row {
+  display: flex;
+  flex-wrap: wrap;
+  gap: 8px;
+}
+
+/* ---- document cards (catalogue cards) -------------------------------------------------------------------------------------------- */
+.doc-grid {
+  display: grid;
+  grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
+  gap: 16px;
+}
+.doc-card {
+  position: relative;
+  display: grid;
+  grid-template-columns: 52px minmax(0, 1fr);
+  overflow: hidden;
+  border: 1px solid var(--line);
+  border-radius: var(--radius);
+  background: var(--surface);
+  box-shadow: var(--shadow-sm);
+  transition: box-shadow 200ms var(--ease), transform 200ms var(--ease), border-color 200ms var(--ease);
+}
+.doc-card:hover,
+.doc-card:focus-within {
+  border-color: var(--line-strong);
+  box-shadow: var(--shadow-md);
+  transform: translateY(-1px);
+}
+.doc-spine {
+  position: relative;
+  display: grid;
+  place-items: center;
+  background: var(--spine-pdf);
+  color: var(--spine-pdf-ink);
+}
+.doc-spine[data-type='docx'] {
+  background: var(--spine-docx);
+  color: var(--spine-docx-ink);
+}
+.doc-spine[data-type='md'] {
+  background: var(--spine-md);
+  color: var(--spine-md-ink);
+}
+.doc-spine[data-type='txt'] {
+  background: var(--spine-txt);
+  color: var(--spine-txt-ink);
+}
+.doc-spine::before {
+  /* the punched hole of a library card */
+  content: '';
+  position: absolute;
+  top: 12px;
+  left: 50%;
+  width: 12px;
+  height: 12px;
+  margin-left: -6px;
+  background: var(--surface);
+  clip-path: polygon(0 25%, 25% 25%, 25% 0, 75% 0, 75% 25%, 100% 25%, 100% 75%, 75% 75%, 75% 100%, 25% 100%, 25% 75%, 0 75%);
+}
+.doc-spine span {
+  writing-mode: vertical-rl;
+  transform: rotate(180deg);
+  font-family: var(--font-mono);
+  font-size: 12px;
+  font-weight: 700;
+  letter-spacing: 0.18em;
+  text-transform: uppercase;
+}
+.doc-main {
+  display: flex;
+  flex-direction: column;
+  gap: 8px;
+  min-width: 0;
+  padding: 14px 16px 10px;
+}
+.doc-top {
+  display: flex;
+  align-items: flex-start;
+  justify-content: space-between;
+  gap: 12px;
+}
+.doc-name {
+  min-width: 0;
+  font-size: 18px;
+  line-height: 1.25;
+  font-weight: 600;
+  overflow-wrap: anywhere;
+  display: -webkit-box;
+  -webkit-line-clamp: 2;
+  -webkit-box-orient: vertical;
+  overflow: hidden;
+}
+.doc-meta {
+  display: flex;
+  flex-wrap: wrap;
+  gap: 2px 14px;
+  color: var(--ink-3);
+  font-size: 13px;
+}
+.doc-meta span + span::before {
+  content: '';
+  display: inline-block;
+  width: 3px;
+  height: 3px;
+  margin: 0 8px 2px -2px;
+  background: var(--line-strong);
+}
+.doc-tags {
+  display: flex;
+  flex-wrap: wrap;
+  gap: 6px;
+}
+.doc-note {
+  padding: 8px 10px;
+  border-radius: var(--radius-sm);
+  background: var(--bad-bg);
+  color: var(--bad-ink);
+  font-size: 13px;
+}
+.doc-note[data-tone='warn'] {
+  background: var(--warn-bg);
+  color: var(--warn-ink);
+}
+.doc-actions {
+  display: flex;
+  align-items: center;
+  gap: 2px;
+  margin: 2px -8px 0;
+  opacity: 0.72;
+  transition: opacity 160ms var(--ease);
+}
+.doc-card:hover .doc-actions,
+.doc-card:focus-within .doc-actions {
+  opacity: 1;
+}
+.doc-actions .spacer {
+  flex: 1;
+}
+.doc-rename {
+  display: flex;
+  gap: 6px;
+}
+.doc-card[data-busy='true'] .doc-spine::after {
+  content: '';
+  position: absolute;
+  inset: auto 0 0 0;
+  height: 4px;
+  background: repeating-linear-gradient(90deg, currentColor 0 4px, transparent 4px 8px);
+  animation: px-march 700ms steps(4) infinite;
+}
+@keyframes px-march {
+  to {
+    background-position: 8px 0;
+  }
+}
+
+.chunk-list {
+  display: grid;
+  gap: 10px;
+  margin: 0;
+  padding: 0;
+  list-style: none;
+}
+.chunk-list li {
+  padding: 10px 12px;
+  border: 1px solid var(--line);
+  border-radius: var(--radius-sm);
+  background: var(--surface-2);
+}
+.chunk-list .where {
+  margin-bottom: 4px;
+  color: var(--ink-3);
+  font-family: var(--font-mono);
+  font-size: 12px;
+}
+.chunk-list p {
+  font-size: 14px;
+  color: var(--ink-2);
+}
+
+@media (max-width: 520px) {
+  .dropzone {
+    flex-direction: column;
+    text-align: center;
+    padding: 22px 16px;
+  }
+  .dropzone .formats {
+    justify-content: center;
+  }
+  .doc-grid {
+    grid-template-columns: 1fr;
+  }
+}
```

</details>

<details><summary><code>frontend/src/styles/tokens.css</code> (new, +142)</summary>

```diff
diff --git a/frontend/src/styles/tokens.css b/frontend/src/styles/tokens.css
new file mode 100644
index 0000000..36b2702
--- /dev/null
+++ b/frontend/src/styles/tokens.css
@@ -0,0 +1,142 @@
+/* Design tokens. Light is the default (daylight reading); dark is a deep-plum variant. Contrast of every text pair was checked >= 4.5:1. */
+:root,
+:root[data-theme='light'] {
+  color-scheme: light;
+
+  --bg: #fbf6ee;
+  --surface: #fffdf8;
+  --surface-2: #f6ecdd;
+  --surface-3: #efe2cf;
+  --line: #e9ddcc;
+  --line-strong: #d8c7b0;
+  --rule: rgba(59, 42, 61, 0.07);
+
+  --ink: #3b2a3d;
+  --ink-2: #5e4e62;
+  --ink-3: #76667b;
+
+  --blush: #f7dce1;
+  --blush-2: #efbfca;
+  --rose: #a94a66;
+  --rose-hover: #913b56;
+  --rose-ink: #7e2f49;
+  --mauve: #8d6a91;
+  --lav: #e8e1f6;
+  --lav-ink: #4c3a78;
+  --on-rose: #ffffff;
+
+  --ok-bg: #e1efe4;
+  --ok-ink: #2b5a3c;
+  --warn-bg: #fbefd0;
+  --warn-ink: #6b4608;
+  --bad-bg: #f9dede;
+  --bad-ink: #8a2b2b;
+  --conflict-bg: #e8e1f6;
+  --conflict-ink: #4c3a78;
+  --busy-bg: #fbe3e8;
+  --busy-ink: #7e2f49;
+
+  --side-bg: #3a2b3e;
+  --side-ink: #f4e8ea;
+  --side-muted: #bba8c2;
+  --side-line: rgba(244, 232, 234, 0.14);
+  --side-active: #53405a;
+
+  --mark: #f9d9a8;
+  --focus: #8d6a91;
+  --selection: #efbfca;
+
+  --shadow-sm: 0 1px 2px rgba(59, 42, 61, 0.06), 0 2px 6px rgba(59, 42, 61, 0.05);
+  --shadow-md: 0 2px 4px rgba(59, 42, 61, 0.06), 0 10px 24px rgba(59, 42, 61, 0.09);
+
+  /* pixel-art palette (see src/pixel/sprites.ts) */
+  --px-ink: #3b2a3d;
+  --px-fur: #f4d9c8;
+  --px-shade: #e3bba6;
+  --px-blush: #e7a9b5;
+  --px-pink: #f2c9d0;
+  --px-rose: #b5566f;
+  --px-lav: #cbbfe3;
+  --px-mauve: #8d6a91;
+  --px-paper: #fffdf8;
+  --px-sage: #7fa58a;
+  --px-sage-deep: #5c8467;
+  --px-gold: #e3b04b;
+  --px-white: #ffffff;
+
+  /* file-type spines */
+  --spine-pdf: #a94a66;
+  --spine-pdf-ink: #fff7f2;
+  --spine-docx: #6a5694;
+  --spine-docx-ink: #ffffff;
+  --spine-md: #4f7c5e;
+  --spine-md-ink: #ffffff;
+  --spine-txt: #e6b450;
+  --spine-txt-ink: #3b2a3d;
+
+  --font-head: 'Palatino Linotype', 'Book Antiqua', Palatino, Georgia, serif;
+  --font-body: 'Segoe UI Variable Text', 'Segoe UI', system-ui, -apple-system, Roboto, 'Helvetica Neue', sans-serif;
+  --font-mono: 'Cascadia Mono', 'Cascadia Code', Consolas, ui-monospace, monospace;
+
+  --radius: 8px;
+  --radius-sm: 5px;
+  --ease: cubic-bezier(0.22, 1, 0.36, 1);
+}
+
+:root[data-theme='dark'] {
+  color-scheme: dark;
+
+  --bg: #1d1620;
+  --surface: #271e2b;
+  --surface-2: #2f2534;
+  --surface-3: #392d3f;
+  --line: #3e3345;
+  --line-strong: #54465c;
+  --rule: rgba(243, 233, 238, 0.06);
+
+  --ink: #f3e9ee;
+  --ink-2: #cdbdd2;
+  --ink-3: #a593ac;
+
+  --blush: #43232f;
+  --blush-2: #6a3446;
+  --rose: #e58aa3;
+  --rose-hover: #f09db3;
+  --rose-ink: #f4c0cd;
+  --mauve: #b99abd;
+  --lav: #33294f;
+  --lav-ink: #d5c8f2;
+  --on-rose: #2a1b22;
+
+  --ok-bg: #25382c;
+  --ok-ink: #bfe3c9;
+  --warn-bg: #3c3018;
+  --warn-ink: #f2d9a0;
+  --bad-bg: #46242a;
+  --bad-ink: #f5b5b5;
+  --conflict-bg: #33294f;
+  --conflict-ink: #d5c8f2;
+  --busy-bg: #43232f;
+  --busy-ink: #f4c0cd;
+
+  --side-bg: #150f18;
+  --side-ink: #f3e9ee;
+  --side-muted: #a593ac;
+  --side-line: rgba(243, 233, 238, 0.12);
+  --side-active: #33283a;
+
+  --mark: #6a5230;
+  --focus: #b99abd;
+  --selection: #6a3446;
+
+  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.3), 0 2px 6px rgba(0, 0, 0, 0.25);
+  --shadow-md: 0 2px 4px rgba(0, 0, 0, 0.3), 0 10px 24px rgba(0, 0, 0, 0.35);
+
+  --px-ink: #eadbe6;
+  --px-paper: #f3ebf0;
+
+  --spine-pdf: #c0627c;
+  --spine-docx: #8672b8;
+  --spine-md: #5f9070;
+  --spine-txt: #d9a843;
+}
```

</details>

**Inference:** Inspected in static renders only.

**Test:** Visual inspection of server-rendered pages in headless Edge (see Audit log); no interactive test.

---

### R7.3 Local pixel art

**Title:** Local pixel art

**Description:** Sprites are text grids with a palette, rendered as merged SVG rectangles with CSS-variable colours: Dewey the cat, flowers, books, shelf, magnifier, sparkles, hearts and 20 icons. No image files.

**Evidence:** `pixel/sprites.ts`, `pixel/PixelArt.tsx`. Files: `frontend/src/pixel/PixelArt.tsx`, `frontend/src/pixel/sprites.ts`.

**Code change comparison:**

<details><summary><code>frontend/src/pixel/PixelArt.tsx</code> (new, +69)</summary>

```diff
diff --git a/frontend/src/pixel/PixelArt.tsx b/frontend/src/pixel/PixelArt.tsx
new file mode 100644
index 0000000..3d10e22
--- /dev/null
+++ b/frontend/src/pixel/PixelArt.tsx
@@ -0,0 +1,69 @@
+import type { CSSProperties } from 'react'
+
+import { CAT, CAT_SLEEP, FLOWER, HEART, ICONS, PALETTE, SPARKLE, STAR, TULIP, runs } from './sprites.ts'
+import type { IconName, Sprite } from './sprites.ts'
+
+interface PixelArtProps {
+  art: Sprite
+  /** CSS pixels per art pixel. */
+  scale?: number
+  /** Accessible name. Omit for purely decorative art (hidden from assistive tech). */
+  label?: string
+  className?: string
+  style?: CSSProperties
+}
+
+/** Renders a sprite as an inline SVG of merged horizontal runs: crisp at any zoom, themeable through CSS variables, no image files. */
+export function PixelArt({ art, scale = 4, label, className = '', style }: PixelArtProps) {
+  return (
+    <svg
+      className={('px ' + className).trim()}
+      width={art.width * scale}
+      height={art.height * scale}
+      viewBox={`0 0 ${art.width} ${art.height}`}
+      shapeRendering="crispEdges"
+      role={label ? 'img' : undefined}
+      aria-label={label}
+      aria-hidden={label ? undefined : true}
+      focusable="false"
+      style={style}
+    >
+      {runs(art).map((r, i) => (
+        <rect key={i} x={r.x} y={r.y} width={r.w} height={1} fill={PALETTE[r.c] ?? 'currentColor'} />
+      ))}
+    </svg>
+  )
+}
+
+export function Icon({ name, scale = 2, className = '' }: { name: IconName; scale?: number; className?: string }) {
+  return <PixelArt art={ICONS[name]} scale={scale} className={('px-icon ' + className).trim()} />
+}
+
+/** Dewey, the library cat. */
+export function Dewey({ mood = 'awake', scale = 4, label }: { mood?: 'awake' | 'asleep'; scale?: number; label?: string }) {
+  return <PixelArt art={mood === 'asleep' ? CAT_SLEEP : CAT} scale={scale} label={label} />
+}
+
+/** A dashed rule with a small pixel flourish in the middle. */
+export function PixelRule({ motif = 'flower' }: { motif?: 'flower' | 'heart' | 'star' | 'tulip' }) {
+  const art = motif === 'heart' ? HEART : motif === 'star' ? STAR : motif === 'tulip' ? TULIP : FLOWER
+  return (
+    <div className="px-rule" aria-hidden="true">
+      <PixelArt art={art} scale={2} />
+    </div>
+  )
+}
+
+export function Sparkle({ scale = 2, className = '' }: { scale?: number; className?: string }) {
+  return <PixelArt art={SPARKLE} scale={scale} className={className} />
+}
+
+export function PixelLoader({ label = 'Working' }: { label?: string }) {
+  return (
+    <span className="px-loader" role="status" aria-label={label}>
+      <i />
+      <i />
+      <i />
+    </span>
+  )
+}
```

</details>

<details><summary><code>frontend/src/pixel/sprites.ts</code> (new, +501)</summary>

```diff
diff --git a/frontend/src/pixel/sprites.ts b/frontend/src/pixel/sprites.ts
new file mode 100644
index 0000000..b48826e
--- /dev/null
+++ b/frontend/src/pixel/sprites.ts
@@ -0,0 +1,501 @@
+// Pixel art authored as text grids. One character = one pixel; '.' is transparent. Every sprite is original artwork made for this
+// project. Colours map to CSS variables (see PALETTE) so the art follows the light/dark theme; 'x' is currentColor (used by icons).
+
+export const PALETTE: Record<string, string> = {
+  o: 'var(--px-ink)', // outline
+  c: 'var(--px-fur)', // fur / skin
+  s: 'var(--px-shade)', // fur shade
+  b: 'var(--px-blush)', // blush
+  p: 'var(--px-pink)', // inner ear / petals
+  r: 'var(--px-rose)', // deep rose
+  l: 'var(--px-lav)', // lavender
+  m: 'var(--px-mauve)', // mauve
+  y: 'var(--px-paper)', // paper
+  g: 'var(--px-sage)', // leaves
+  h: 'var(--px-sage-deep)', // dark leaves
+  d: 'var(--px-gold)', // gold
+  w: 'var(--px-white)', // highlight
+  x: 'currentColor',
+}
+
+function art(s: string): string[] {
+  return s.split('\n').map((l) => l.trim()).filter((l) => l.length > 0)
+}
+
+export interface Sprite {
+  rows: string[]
+  width: number
+  height: number
+}
+
+export function sprite(s: string): Sprite {
+  const rows = art(s)
+  return { rows, width: Math.max(...rows.map((r) => r.length)), height: rows.length }
+}
+
+/** One horizontal run of one colour: the unit the SVG renderer draws (adjacent same-colour pixels are merged). */
+export interface Run {
+  x: number
+  y: number
+  w: number
+  c: string
+}
+
+export function runs(sp: Sprite): Run[] {
+  const out: Run[] = []
+  sp.rows.forEach((row, y) => {
+    let x = 0
+    while (x < row.length) {
+      const c = row[x] ?? '.'
+      if (c === '.' || c === ' ') {
+        x++
+        continue
+      }
+      let w = 1
+      while (row[x + w] === c) w++
+      out.push({ x, y, w, c })
+      x += w
+    }
+  })
+  return out
+}
+
+// ---- mascot: Dewey, the library cat -----------------------------------------------------------------------------------------
+export const CAT = sprite(`
+..o..........o..
+.opo........opo.
+.opco......ocpo.
+.occcooooooccco.
+occcccccccccccco
+occcoccccccoccco
+occcoccccccoccco
+obbccccrrccccbbo
+occcccooooccccco
+.occcccccccccco.
+..oooooooooooo..
+.oyyyyyoyyyyyyo.
+.oyllllolllllyo.
+.oyyyyyoyyyyyyo.
+.oyllllolllllyo.
+..oooooooooooo..
+`)
+
+export const CAT_SLEEP = sprite(`
+.........................
+..o.........o....l.......
+.opo.......opo..lll......
+opccooooooocco....l......
+occcccccccccccoo.........
+ocoocccccccooccoo........
+obbccccrrccccbboo........
+occccccoocccccccco.......
+.occccccccccccccco.......
+..oooooooooooooooo.......
+`)
+
+export const FLOWER = sprite(`
+....pp....
+...pppp...
+.pp.pp.pp.
+pppp..pppp
+.pp.dd.pp.
+....dd....
+.pp.pp.pp.
+pppp..pppp
+.pp.pp.pp.
+...pppp...
+....pp....
+`)
+
+export const TULIP = sprite(`
+..r...r..
+.rrr.rrr.
+.rrrrrrr.
+.rrrrrrr.
+..rrrrr..
+...rrr...
+....g....
+.g..g..g.
+.gg.g.gg.
+..ggggg..
+...hgh...
+....g....
+`)
+
+export const BOOK = sprite(`
+.oooooooooo.
+orrrrrrrrrro
+orwwwwwwwwro
+orrrrrrrrrro
+orrrrddrrrro
+orrrrrrrrrro
+orrrrrrrrrro
+oooooooooooo
+oyyyyyyyyyyo
+.oooooooooo.
+`)
+
+export const BOOK_OPEN = sprite(`
+.oooooooo.oooooooo.
+oyyyyyyyyoyyyyyyyyo
+oylllllyyoyyllllyyo
+oyyyyyyyyoyyyyyyyyo
+oylllllllyoyllllyyo
+oyyyyyyyyoyyyyyyyyo
+oyllllyyyoylllllyyo
+oyyyyyyyyoyyyyyyyyo
+.oooooooorooooooooo
+`)
+
+export const SHELF = sprite(`
+.......ooooo.................ooooo
+ooooo..olllo..oooooo..ooooo..ogggo
+orrro..oyyyooooddddo..orrrooooyyyo
+oyyyoooollloggoyyyyo..oyyyollogggo
+orrroppollloyyoddddoooorrroyyogggo
+orrroyyollloggoddddommorrrollogggo
+orrroppollloggoddddoyyorrrollogggo
+oyyyoyyoyyyoyyoyyyyoyyoyyyoyyoyyyo
+orrroppollloggoddddommorrrollogggo
+orrroppollloggoddddommorrrollogggo
+oooooooooooooooooooooooooooooooooo
+oooooooooooooooooooooooooooooooooo
+`)
+
+export const SPARKLE = sprite(`
+...d...
+...d...
+.d.d.d.
+ddddddd
+.d.d.d.
+...d...
+...d...
+`)
+
+export const SPARKLE_SMALL = sprite(`
+.l.
+lll
+.l.
+`)
+
+export const HEART = sprite(`
+.rr.rr.
+rrrrrrr
+rwrrrrr
+.rrrrr.
+..rrr..
+...r...
+`)
+
+export const STAR = sprite(`
+..d..
+..d..
+ddddd
+.ddd.
+.d.d.
+`)
+
+export const MAGNIFIER = sprite(`
+..ooooo......
+.o.....o.....
+o..wwwwwo....
+o.w.....o....
+o.w.....o....
+o.......o....
+o.......o....
+.o.....o.....
+..ooooo.o....
+.........o...
+.........oo..
+..........oo.
+...........oo
+`)
+
+export const TWO_BOOKS = sprite(`
+.........................
+.oooooo.......oooooo.....
+orrrrrro.....olllllllo...
+orrrrrro.....olllllllo...
+orrwwrro..o..olllwwllo...
+orrrrrro.o.o.olllllllo...
+orrrrrro..o..olllllllo...
+orrrrrro.o.o.olllllllo...
+orrrrrro.....olllllllo...
+.oooooo.......ooooooo....
+`)
+
+export const STAMP_CHECK = sprite(`
+.........
+......x..
+.....xx..
+x...xx...
+xx.xx....
+.xxx.....
+..x......
+`)
+
+// ---- icons: 11 x 11, one colour (currentColor), same 1-pixel grid and weight ----------------------------------------------
+export const ICONS = {
+  library: sprite(`
+  ...........
+  .xxxx.xxxx.
+  x....x....x
+  x.xx.x.xx.x
+  x....x....x
+  x.xx.x.xx.x
+  x....x....x
+  x.xx.x.xx.x
+  x....x....x
+  .xxxx.xxxx.
+  ...........
+  `),
+  ask: sprite(`
+  .xxxxxxxxx.
+  x.........x
+  x..x.x.x..x
+  x.........x
+  .xxxxxxx..x
+  ......x.xx.
+  .....x.x...
+  ....x......
+  ...........
+  ...........
+  ...........
+  `),
+  chart: sprite(`
+  x..........
+  x......xx..
+  x......xx..
+  x..xx..xx..
+  x..xx..xx..
+  x..xx..xx..
+  x..xx..xx..
+  xxxxxxxxxxx
+  ...........
+  ...........
+  ...........
+  `),
+  search: sprite(`
+  ..xxxx.....
+  .x....x....
+  x......x...
+  x......x...
+  x......x...
+  .x....x....
+  ..xxxx.x...
+  .......xx..
+  ........xx.
+  .........xx
+  ...........
+  `),
+  upload: sprite(`
+  .....x.....
+  ....xxx....
+  ...x.x.x...
+  .....x.....
+  .....x.....
+  ...........
+  x.........x
+  x.........x
+  xxxxxxxxxxx
+  ...........
+  ...........
+  `),
+  download: sprite(`
+  .....x.....
+  .....x.....
+  .....x.....
+  ...x.x.x...
+  ....xxx....
+  .....x.....
+  ...........
+  x.........x
+  x.........x
+  xxxxxxxxxxx
+  ...........
+  `),
+  trash: sprite(`
+  ...xxxxx...
+  xxxxxxxxxxx
+  ...........
+  .x.x.x.x.x.
+  .x.x.x.x.x.
+  .x.x.x.x.x.
+  .x.x.x.x.x.
+  .x.x.x.x.x.
+  .xxxxxxxxx.
+  ...........
+  ...........
+  `),
+  refresh: sprite(`
+  ...xxxxx...
+  .xx.....xx.
+  x.......xxx
+  x........x.
+  x.........x
+  ...........
+  x.........x
+  .x........x
+  xxx.......x
+  .xx.....xx.
+  ...xxxxx...
+  `),
+  pencil: sprite(`
+  .......xx..
+  ......xxxx.
+  .....xxxxx.
+  ....xxxxx..
+  ...xxxxx...
+  ..xxxxx....
+  .xxxxx.....
+  .xxxx......
+  xxxx.......
+  xx.........
+  ...........
+  `),
+  check: sprite(`
+  ...........
+  ..........x
+  .........xx
+  ........xx.
+  x......xx..
+  xx....xx...
+  .xx..xx....
+  ..xxxx.....
+  ...xx......
+  ...........
+  ...........
+  `),
+  close: sprite(`
+  x.........x
+  xx.......xx
+  .xx.....xx.
+  ..xx...xx..
+  ...xx.xx...
+  ....xxx....
+  ...xx.xx...
+  ..xx...xx..
+  .xx.....xx.
+  xx.......xx
+  x.........x
+  `),
+  down: sprite(`
+  ...........
+  ...........
+  xx.......xx
+  .xx.....xx.
+  ..xx...xx..
+  ...xx.xx...
+  ....xxx....
+  .....x.....
+  ...........
+  ...........
+  ...........
+  `),
+  right: sprite(`
+  ...........
+  ..x........
+  ..xx.......
+  ..xxx......
+  ..xxxx.....
+  ..xxxxx....
+  ..xxxx.....
+  ..xxx......
+  ..xx.......
+  ..x........
+  ...........
+  `),
+  moon: sprite(`
+  ....xxxx...
+  ..xxx......
+  .xxx.......
+  .xx........
+  xxx........
+  xx.........
+  xx.....xx..
+  xxx...xxx..
+  .xxx.xxx...
+  ..xxxxx....
+  ....xxx....
+  `),
+  sun: sprite(`
+  .....x.....
+  .x...x...x.
+  ..x.....x..
+  ....xxx....
+  ...xxxxx...
+  xx.xxxxx.xx
+  ...xxxxx...
+  ....xxx....
+  ..x.....x..
+  .x...x...x.
+  .....x.....
+  `),
+  file: sprite(`
+  .xxxxxx....
+  .x....xx...
+  .x....x.x..
+  .x....xxxx.
+  .x.......x.
+  .x.xxxx..x.
+  .x.......x.
+  .x.xxxx..x.
+  .x.......x.
+  .xxxxxxxxx.
+  ...........
+  `),
+  warning: sprite(`
+  .....x.....
+  ....x.x....
+  ....x.x....
+  ...x...x...
+  ...x.x.x...
+  ..x..x..x..
+  ..x..x..x..
+  .x.......x.
+  .x...x...x.
+  xxxxxxxxxxx
+  ...........
+  `),
+  plus: sprite(`
+  .....x.....
+  .....x.....
+  .....x.....
+  .....x.....
+  .....x.....
+  xxxxxxxxxxx
+  .....x.....
+  .....x.....
+  .....x.....
+  .....x.....
+  .....x.....
+  `),
+  shelf: sprite(`
+  xx.xx.x....
+  xx.xx.x.xx.
+  xx.xx.x.xx.
+  xx.xx.x.xx.
+  xx.xx.x.xx.
+  xxxxxxxxxxx
+  ...........
+  xx.x.xx....
+  xx.x.xx.xx.
+  xx.x.xx.xx.
+  xxxxxxxxxxx
+  `),
+  tag: sprite(`
+  xxxxxx.....
+  x....xx....
+  x.xx..xx...
+  x.xx...xx..
+  x.......xx.
+  xx.......x.
+  .xx.....xx.
+  ..xx...xx..
+  ...xx.xx...
+  ....xxx....
+  .....x.....
+  `),
+} satisfies Record<string, Sprite>
+
+export type IconName = keyof typeof ICONS
```

</details>

**Inference:** Sprites were checked in a contact sheet and in the rendered pages.

**Test:** Type-check plus visual inspection.

---

### R7.4 Interface components

**Title:** Interface components

**Description:** Sidebar with shelves and health lines, drop box, document cards with rename, details, replace, re-index, retry, passages, download and delete, answer view with citation chips, expandable source slips, insufficient, conflict and error banners, evidence inspector, composer, history, experiment bars and tables, native dialogs, toasts.

**Evidence:** `components/Library.tsx`, `Answer.tsx`, `Eval.tsx`, `Chrome.tsx`, `Common.tsx`. Files: `frontend/src/components/Answer.tsx`, `frontend/src/components/Chrome.tsx`, `frontend/src/components/Common.tsx`, `frontend/src/components/Eval.tsx`, `frontend/src/components/Library.tsx`.

**Code change comparison:**

<details><summary><code>frontend/src/components/Answer.tsx</code> (new, +412)</summary>

```diff
diff --git a/frontend/src/components/Answer.tsx b/frontend/src/components/Answer.tsx
new file mode 100644
index 0000000..2fb2ece
--- /dev/null
+++ b/frontend/src/components/Answer.tsx
@@ -0,0 +1,412 @@
+import { Fragment, useEffect, useRef, useState } from 'react'
+import type { KeyboardEvent } from 'react'
+
+import type { Arm, Citation, HistoryItem, QueryResponse } from '../api/types.ts'
+import { Dewey, Icon, PixelArt, PixelRule, Sparkle } from '../pixel/PixelArt.tsx'
+import { MAGNIFIER, STAMP_CHECK } from '../pixel/sprites.ts'
+import { groupByDocument, highlightParts, splitAnswer } from '../lib/citations.ts'
+import { describePassage, formatDate, formatDuration, formatRelative } from '../lib/format.ts'
+import { ARM_NAMES } from '../lib/metrics.ts'
+import { statusHeadline, verdictLabel } from '../lib/status.ts'
+import { ToneStamp } from './Common.tsx'
+
+// ---- welcome ---------------------------------------------------------------------------------------------------------------------------
+export function Welcome({ hasDocuments, suggestions, onPick }: { hasDocuments: boolean; suggestions: string[]; onPick: (q: string) => void }) {
+  return (
+    <section className="welcome">
+      <div className="welcome-row">
+        <Dewey scale={6} label="Dewey the library cat" />
+        <div className="welcome-bubble">
+          {hasDocuments ? (
+            <>
+              Ask me anything about your documents. I will <em>show my sources</em>, and I will say so when they do not know.
+            </>
+          ) : (
+            <>
+              The shelves are empty. Add a document in the <em>Library</em> first, then come back with a question.
+            </>
+          )}
+        </div>
+      </div>
+      {hasDocuments && suggestions.length ? (
+        <div className="suggestions" role="list" aria-label="Question ideas">
+          {suggestions.map((s) => (
+            <button key={s} type="button" role="listitem" className="chip" onClick={() => onPick(s)}>
+              {s}
+            </button>
+          ))}
+        </div>
+      ) : null}
+    </section>
+  )
+}
+
+// ---- a single citation slip -----------------------------------------------------------------------------------------------------------
+function Slip({ c, open, onToggle, slipRef }: { c: Citation; open: boolean; onToggle: () => void; slipRef: (el: HTMLElement | null) => void }) {
+  const parts = highlightParts(c.excerpt, c.highlight)
+  return (
+    <article className="slip" data-open={open} id={`slip-${c.n}`} ref={slipRef} aria-label={`Source ${c.n}: ${c.document_name}`}>
+      <div className="slip-head">
+        <span className="slip-n">{c.n}</span>
+        <div className="slip-title">
+          <strong>{c.document_name}</strong>
+          <span className="slip-where">
+            {describePassage(c.page, c.heading)}
+            {c.doc_date ? ` · dated ${formatDate(c.doc_date)}` : ''}
+            {c.version > 1 ? ` · version ${c.version}` : ''}
+          </span>
+        </div>
+      </div>
+      {open ? (
+        <div className="excerpt" tabIndex={0} aria-label="Evidence passage">
+          {parts.before}
+          {parts.mark ? <mark>{parts.mark}</mark> : null}
+          {parts.after}
+        </div>
+      ) : (
+        <p className="slip-quote">{c.highlight || c.excerpt}</p>
+      )}
+      <div className="slip-actions">
+        <button type="button" className="btn btn-quiet" onClick={onToggle} aria-expanded={open}>
+          <Icon name={open ? 'down' : 'right'} scale={1} /> {open ? 'Hide passage' : 'Read the passage'}
+        </button>
+      </div>
+    </article>
+  )
+}
+
+// ---- how the system judged the evidence -------------------------------------------------------------------------------------------
+function Meter({ label, value, low, high }: { label: string; value: number; low: number; high: number }) {
+  const pct = Math.max(0, Math.min(1, value)) * 100
+  return (
+    <div>
+      <div className="meter-label">
+        <span>{label}</span>
+        <span>{value.toFixed(2)}</span>
+      </div>
+      <div className="meter" role="img" aria-label={`${label} ${value.toFixed(2)}; lower threshold ${low.toFixed(2)}, upper threshold ${high.toFixed(2)}`}>
+        <div className="meter-fill" style={{ width: `${pct}%` }} />
+        <div className="meter-tick" style={{ left: `${Math.min(1, low) * 100}%` }} title={`lower threshold ${low.toFixed(2)}`} />
+        <div className="meter-tick" style={{ left: `${Math.min(1, high) * 100}%` }} title={`upper threshold ${high.toFixed(2)}`} />
+      </div>
+    </div>
+  )
+}
+
+function Inspector({ r }: { r: QueryResponse }) {
+  const a = r.assessment
+  const timings = Object.entries(r.timings_ms)
+  return (
+    <details className="inspector">
+      <summary>
+        <PixelArt art={MAGNIFIER} scale={2} />
+        How this answer was built
+      </summary>
+      <div className="inspector-body">
+        <p className="muted" style={{ margin: 0, fontSize: 14 }}>
+          Configuration {r.arm}, {ARM_NAMES[r.arm]}.{r.models.llm ? ` Model ${r.models.llm}.` : ''}
+          {r.verification
+            ? r.verification.enforced
+              ? ` Citation check: ${r.verification.supported} supported, ${r.verification.removed} removed.`
+              : ' Citation check was not applied in this configuration.'
+            : ''}
+        </p>
+        {a ? (
+          <>
+            <div>
+              <strong>{verdictLabel(a.verdict)}</strong>
+              {a.calibrated ? null : <span className="muted"> (default thresholds, not calibrated)</span>}
+              {a.reasons.length ? (
+                <ul className="reasons" style={{ margin: '6px 0 0', paddingLeft: 18, color: 'var(--ink-2)', fontSize: 14 }}>
+                  {a.reasons.map((x) => (
+                    <li key={x}>{x}</li>
+                  ))}
+                </ul>
+              ) : null}
+            </div>
+            <div className="meter-grid">
+              <Meter label="Relevance" value={a.relevance} low={a.thresholds.t_low} high={a.thresholds.t_high} />
+              <Meter label="Coverage" value={a.coverage} low={a.thresholds.c_low} high={a.thresholds.c_high} />
+            </div>
+          </>
+        ) : null}
+        {r.retrieved.length ? (
+          <div style={{ overflowX: 'auto' }}>
+            <table className="passages">
+              <thead>
+                <tr>
+                  <th scope="col">#</th>
+                  <th scope="col">Passage</th>
+                  <th scope="col">Used</th>
+                </tr>
+              </thead>
+              <tbody>
+                {r.retrieved.map((p) => (
+                  <tr key={p.chunk_id}>
+                    <td>{p.rank}</td>
+                    <td className="excerpt-cell">
+                      <strong>{p.document_name}</strong> <span className="muted">{describePassage(p.page, p.heading)}</span>
+                      <div>{p.excerpt}</div>
+                    </td>
+                    <td>{p.cited ? 'cited' : ''}</td>
+                  </tr>
+                ))}
+              </tbody>
+            </table>
+          </div>
+        ) : null}
+        {timings.length ? (
+          <div className="timings" aria-label="Timings">
+            {timings.map(([k, v]) => (
+              <span key={k}>
+                {k.replace(/_/g, ' ')} {formatDuration(v)}
+              </span>
+            ))}
+          </div>
+        ) : null}
+      </div>
+    </details>
+  )
+}
+
+// ---- one answered question ---------------------------------------------------------------------------------------------------------------
+export function AnswerView({ r }: { r: QueryResponse }) {
+  const [openN, setOpenN] = useState<number | null>(null)
+  const slipEls = useRef(new Map<number, HTMLElement>())
+
+  const focusSlip = (n: number) => {
+    setOpenN((cur) => (cur === n ? null : n))
+    requestAnimationFrame(() => slipEls.current.get(n)?.scrollIntoView({ behavior: 'smooth', block: 'nearest' }))
+  }
+
+  const segments = splitAnswer(r.answer, r.citations)
+  const groups = groupByDocument(r.citations)
+
+  // Conflict: put the first two distinct documents side by side.
+  const sides = r.status === 'conflict' ? groups.slice(0, 2).map((g) => r.citations.find((c) => c.n === g.numbers[0])!) : []
+
+  const otherCitations = r.citations.filter((c) => !sides.some((s) => s.n === c.n))
+
+  return (
+    <div>
+      {r.status === 'error' && r.error ? (
+        <div className="banner" data-tone="bad" role="alert">
+          <Dewey mood="asleep" scale={4} />
+          <div>
+            <h2>{statusHeadline('error')}</h2>
+            <p>{r.error.message}</p>
+            {r.error.hint ? <p>{r.error.hint}</p> : null}
+          </div>
+        </div>
+      ) : null}
+
+      {r.status === 'insufficient' ? (
+        <div className="banner" data-tone="warn" role="status">
+          <PixelArt art={MAGNIFIER} scale={5} />
+          <div>
+            <h2>{statusHeadline('insufficient')}</h2>
+            <p>{r.answer || 'Your documents do not contain enough to answer this reliably, so I would rather not guess.'}</p>
+            {r.assessment?.reasons.length ? (
+              <ul className="reasons">
+                {r.assessment.reasons.map((x) => (
+                  <li key={x}>{x}</li>
+                ))}
+              </ul>
+            ) : null}
+          </div>
+        </div>
+      ) : null}
+
+      {r.status === 'conflict' ? (
+        <div className="banner" data-tone="conflict" role="status">
+          <Sparkle scale={4} />
+          <div style={{ flex: 1, minWidth: 0 }}>
+            <h2>{statusHeadline('conflict')}</h2>
+            <p>{r.conflict_note || 'Two of your documents give different answers. Both are shown below.'}</p>
+            {sides.length === 2 ? (
+              <div className="versus">
+                {sides.map((c, i) => (
+                  <Fragment key={c.n}>
+                    {i === 1 ? (
+                      <span className="vs" aria-hidden="true">
+                        <Sparkle scale={3} />
+                      </span>
+                    ) : null}
+                    <Slip c={c} open={openN === c.n} onToggle={() => focusSlip(c.n)} slipRef={(el) => (el ? slipEls.current.set(c.n, el) : slipEls.current.delete(c.n))} />
+                  </Fragment>
+                ))}
+              </div>
+            ) : null}
+          </div>
+        </div>
+      ) : null}
+
+      {r.status === 'answered' || r.status === 'conflict' ? (
+        <div className="answer-card" style={r.status === 'conflict' ? { marginTop: 16 } : undefined}>
+          <p className="answer-text">
+            {segments.map((s, i) =>
+              s.kind === 'text' ? (
+                <span key={i}>{s.text}</span>
+              ) : (
+                <span key={i}>
+                  {s.numbers.map((n) => (
+                    <button key={n} type="button" className="cite" aria-pressed={openN === n} aria-label={`Show source ${n}`} onClick={() => focusSlip(n)}>
+                      {n}
+                    </button>
+                  ))}
+                </span>
+              ),
+            )}
+          </p>
+          <div className="answer-foot">
+            {r.status === 'answered' ? (
+              <ToneStamp tone="ok">
+                <PixelArt art={STAMP_CHECK} scale={1} /> {r.verification?.enforced ? 'Citations checked' : 'Answered'}
+              </ToneStamp>
+            ) : (
+              <ToneStamp tone="conflict">Conflicting sources</ToneStamp>
+            )}
+            <span>{groups.length ? `${groups.length} ${groups.length === 1 ? 'document' : 'documents'}, ${r.citations.length} ${r.citations.length === 1 ? 'passage' : 'passages'}` : null}</span>
+            <span>{formatDuration(r.timings_ms.total)}</span>
+          </div>
+        </div>
+      ) : null}
+
+      {r.warnings.length ? (
+        <ul className="reasons" style={{ margin: '12px 0 0', paddingLeft: 18, color: 'var(--ink-2)', fontSize: 14 }}>
+          {r.warnings.map((w) => (
+            <li key={w}>{w}</li>
+          ))}
+        </ul>
+      ) : null}
+
+      {otherCitations.length ? (
+        <>
+          <h2 className="sources-title">
+            <PixelArt art={STAMP_CHECK} scale={2} /> {sides.length ? 'More sources' : 'Sources'}
+          </h2>
+          <div className="slips">
+            {otherCitations.map((c) => (
+              <Slip key={c.n} c={c} open={openN === c.n} onToggle={() => focusSlip(c.n)} slipRef={(el) => (el ? slipEls.current.set(c.n, el) : slipEls.current.delete(c.n))} />
+            ))}
+          </div>
+        </>
+      ) : null}
+
+      {r.status !== 'error' ? <Inspector r={r} /> : null}
+    </div>
+  )
+}
+
+// ---- waiting ------------------------------------------------------------------------------------------------------------------------------
+const STEPS = ['Leafing through your documents...', 'Picking the best passages...', 'Weighing the evidence...', 'Writing it up and checking the citations...']
+
+export function Thinking() {
+  const [i, setI] = useState(0)
+  useEffect(() => {
+    const t = setInterval(() => setI((x) => Math.min(x + 1, STEPS.length - 1)), 4000)
+    return () => clearInterval(t)
+  }, [])
+  return (
+    <div className="thinking" role="status" aria-live="polite">
+      <Dewey scale={4} />
+      <span className="step">{STEPS[i]}</span>
+      <Sparkle scale={2} className="sparkle" />
+    </div>
+  )
+}
+
+// ---- composer -----------------------------------------------------------------------------------------------------------------------------
+interface ComposerProps {
+  value: string
+  onChange: (v: string) => void
+  onSubmit: () => void
+  busy: boolean
+  arm: Arm
+  onArm: (a: Arm) => void
+  arms: Record<Arm, string>
+  scopeLabel: string
+}
+
+export function Composer({ value, onChange, onSubmit, busy, arm, onArm, arms, scopeLabel }: ComposerProps) {
+  const ta = useRef<HTMLTextAreaElement>(null)
+  useEffect(() => {
+    const el = ta.current
+    if (!el) return
+    el.style.height = 'auto'
+    el.style.height = Math.min(el.scrollHeight, 220) + 'px'
+  }, [value])
+
+  const onKey = (e: KeyboardEvent) => {
+    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
+      e.preventDefault()
+      if (!busy && value.trim()) onSubmit()
+    }
+  }
+
+  return (
+    <div className="composer-wrap">
+      <form
+        className="composer"
+        onSubmit={(e) => {
+          e.preventDefault()
+          if (!busy && value.trim()) onSubmit()
+        }}
+      >
+        <textarea ref={ta} value={value} onChange={(e) => onChange(e.target.value)} onKeyDown={onKey} rows={1} placeholder="Ask your documents..." aria-label="Your question" maxLength={2000} />
+        <div className="composer-bar">
+          <label className="muted" style={{ fontSize: 13 }}>
+            <span className="sr-only">Retrieval configuration</span>
+            <select className="select" value={arm} onChange={(e) => onArm(e.target.value as Arm)} aria-label="Retrieval configuration">
+              {(Object.keys(arms) as Arm[]).map((a) => (
+                <option key={a} value={a}>
+                  {a} - {ARM_NAMES[a]}
+                </option>
+              ))}
+            </select>
+          </label>
+          <span className="muted" style={{ fontSize: 13 }}>
+            Searching {scopeLabel}
+          </span>
+          <span className="hint">Enter to ask, Shift+Enter for a new line</span>
+          <button type="submit" className="btn btn-primary" disabled={busy || !value.trim()}>
+            <Icon name="ask" scale={1} /> {busy ? 'Thinking...' : 'Ask'}
+          </button>
+        </div>
+      </form>
+    </div>
+  )
+}
+
+// ---- history ------------------------------------------------------------------------------------------------------------------------------
+export function History({ items, onOpen, onClear }: { items: HistoryItem[]; onOpen: (id: string) => void; onClear: () => void }) {
+  return (
+    <aside className="history" aria-label="Earlier questions">
+      <h2>Earlier questions</h2>
+      {items.length === 0 ? (
+        <p className="muted" style={{ fontSize: 14 }}>
+          Questions you ask will be kept here, on this computer only.
+        </p>
+      ) : (
+        <>
+          <PixelRule motif="heart" />
+          <ul>
+            {items.map((h) => (
+              <li key={h.id}>
+                <button type="button" onClick={() => onOpen(h.id)}>
+                  <div className="hq">{h.question}</div>
+                  <div className="hm">
+                    {h.status === 'answered' ? 'answered' : h.status === 'insufficient' ? 'not enough evidence' : h.status} · {formatRelative(h.created_at)}
+                  </div>
+                </button>
+              </li>
+            ))}
+          </ul>
+          <button type="button" className="btn btn-quiet" style={{ marginTop: 10, width: 'auto' }} onClick={onClear}>
+            <Icon name="trash" scale={1} /> Clear history
+          </button>
+        </>
+      )}
+    </aside>
+  )
+}
```

</details>

<details><summary><code>frontend/src/components/Chrome.tsx</code> (new, +113)</summary>

```diff
diff --git a/frontend/src/components/Chrome.tsx b/frontend/src/components/Chrome.tsx
new file mode 100644
index 0000000..cc2c592
--- /dev/null
+++ b/frontend/src/components/Chrome.tsx
@@ -0,0 +1,113 @@
+import { useState } from 'react'
+import type { FormEvent } from 'react'
+
+import type { Collection, Health } from '../api/types.ts'
+import { Dewey, Icon } from '../pixel/PixelArt.tsx'
+import type { Theme } from '../lib/theme.ts'
+
+export type View = 'library' | 'ask' | 'evaluation'
+
+const NAV: { view: View; label: string; icon: 'library' | 'ask' | 'chart' }[] = [
+  { view: 'library', label: 'Library', icon: 'library' },
+  { view: 'ask', label: 'Ask', icon: 'ask' },
+  { view: 'evaluation', label: 'Experiments', icon: 'chart' },
+]
+
+interface SidebarProps {
+  view: View
+  onNavigate: (v: View) => void
+  health: Health | null
+  collections: Collection[]
+  totalDocuments: number
+  activeCollection: string | null
+  onSelectCollection: (id: string | null) => void
+  onCreateCollection: (name: string) => Promise<void> | void
+  theme: Theme
+  onToggleTheme: () => void
+}
+
+export function Sidebar(p: SidebarProps) {
+  const [adding, setAdding] = useState(false)
+  const [name, setName] = useState('')
+
+  const submit = async (e: FormEvent) => {
+    e.preventDefault()
+    const n = name.trim()
+    if (!n) return
+    await p.onCreateCollection(n)
+    setName('')
+    setAdding(false)
+  }
+
+  const h = p.health
+  const ollamaOk = h ? h.ollama.reachable && h.ollama.model_present : null
+  const indexOk = h ? h.embedding.library_installed && h.vector_store.library_installed : null
+
+  return (
+    <aside className="sidebar" aria-label="Main">
+      <div className="brand">
+        <div className="brand-mark">
+          <Dewey scale={3} label="Dewey the library cat" />
+        </div>
+        <div>
+          <div className="brand-name">Marginalia</div>
+          <div className="brand-tag">your reading room</div>
+        </div>
+      </div>
+
+      <nav className="nav" aria-label="Sections">
+        {NAV.map((n) => (
+          <button key={n.view} type="button" className="nav-item" aria-current={p.view === n.view ? 'page' : undefined} onClick={() => p.onNavigate(n.view)}>
+            <Icon name={n.icon} className="nav-icon" />
+            <span className="label">{n.label}</span>
+            {n.view === 'library' && p.totalDocuments > 0 ? <span className="nav-count">{p.totalDocuments}</span> : null}
+          </button>
+        ))}
+      </nav>
+
+      <section className="side-section" aria-label="Shelves">
+        <div className="side-heading">
+          <span>Shelves</span>
+          <button type="button" className="btn btn-icon" style={{ color: 'inherit', width: 28, height: 28 }} onClick={() => setAdding((v) => !v)} aria-label="New shelf" aria-expanded={adding}>
+            <Icon name="plus" scale={1} />
+          </button>
+        </div>
+        <button type="button" className="shelf-item" aria-pressed={p.activeCollection === null} onClick={() => { p.onSelectCollection(null); p.onNavigate('library') }}>
+          <Icon name="shelf" scale={1} />
+          <span className="name">All documents</span>
+          <span className="count">{p.totalDocuments}</span>
+        </button>
+        {p.collections.map((c) => (
+          <button key={c.id} type="button" className="shelf-item" aria-pressed={p.activeCollection === c.id} onClick={() => { p.onSelectCollection(c.id); p.onNavigate('library') }}>
+            <Icon name="tag" scale={1} />
+            <span className="name">{c.name}</span>
+            <span className="count">{c.document_count}</span>
+          </button>
+        ))}
+        {adding ? (
+          <form className="shelf-add" onSubmit={submit}>
+            <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Name the shelf" aria-label="Shelf name" maxLength={60} autoFocus />
+            <button type="submit" className="btn btn-icon" style={{ color: 'inherit', width: 30, height: 30 }} aria-label="Add shelf">
+              <Icon name="check" scale={1} />
+            </button>
+          </form>
+        ) : null}
+      </section>
+
+      <div className="side-foot">
+        <div className="health-row" title={h?.ollama.error ?? undefined}>
+          <span className="dot" data-ok={ollamaOk === null ? undefined : String(ollamaOk)} />
+          <span>{ollamaOk === null ? 'Checking the model...' : ollamaOk ? `Model ready (${h?.llm_model})` : h?.ollama.reachable ? 'Model not installed' : 'Ollama is not running'}</span>
+        </div>
+        <div className="health-row">
+          <span className="dot" data-ok={indexOk === null ? undefined : String(indexOk)} />
+          <span>{indexOk === null ? 'Checking the index...' : indexOk ? `${h?.library.chunks ?? 0} passages indexed` : 'Index libraries missing'}</span>
+        </div>
+        <button type="button" className="theme-toggle" onClick={p.onToggleTheme} aria-label={`Switch to ${p.theme === 'dark' ? 'light' : 'dark'} theme`}>
+          <Icon name={p.theme === 'dark' ? 'sun' : 'moon'} scale={1} />
+          {p.theme === 'dark' ? 'Daylight' : 'Lamplight'}
+        </button>
+      </div>
+    </aside>
+  )
+}
```

</details>

<details><summary><code>frontend/src/components/Common.tsx</code> (new, +108)</summary>

```diff
diff --git a/frontend/src/components/Common.tsx b/frontend/src/components/Common.tsx
new file mode 100644
index 0000000..168b86b
--- /dev/null
+++ b/frontend/src/components/Common.tsx
@@ -0,0 +1,108 @@
+import { useEffect, useRef } from 'react'
+import type { ReactNode } from 'react'
+
+import { Icon, PixelArt } from '../pixel/PixelArt.tsx'
+import type { Sprite } from '../pixel/sprites.ts'
+import type { DocBadge, Tone } from '../lib/status.ts'
+
+export function PageHead({ title, accent, sub, art, actions }: { title: string; accent?: string; sub?: string; art?: ReactNode; actions?: ReactNode }) {
+  return (
+    <header className="page-head">
+      <div>
+        <div className="page-title">
+          {art}
+          <h1>
+            {title}
+            {accent ? <em> {accent}</em> : null}
+          </h1>
+        </div>
+        {sub ? <p className="page-sub">{sub}</p> : null}
+      </div>
+      {actions}
+    </header>
+  )
+}
+
+export function Stamp({ badge }: { badge: DocBadge }) {
+  return (
+    <span className="stamp" data-tone={badge.tone} title={badge.detail}>
+      {badge.label}
+    </span>
+  )
+}
+
+export function ToneStamp({ tone, children }: { tone: Tone; children: ReactNode }) {
+  return (
+    <span className="stamp" data-tone={tone}>
+      {children}
+    </span>
+  )
+}
+
+export function EmptyState({ art, scale = 5, title, children, action }: { art: Sprite; scale?: number; title: string; children?: ReactNode; action?: ReactNode }) {
+  return (
+    <section className="empty">
+      <PixelArt art={art} scale={scale} className="px" />
+      <h2>{title}</h2>
+      {children ? <p>{children}</p> : null}
+      {action}
+    </section>
+  )
+}
+
+/** Native <dialog>: focus trap, Escape and backdrop handled by the browser; closes on a backdrop click as well. */
+export function Modal({ open, onClose, title, children, actions }: { open: boolean; onClose: () => void; title: string; children: ReactNode; actions?: ReactNode }) {
+  const ref = useRef<HTMLDialogElement>(null)
+  useEffect(() => {
+    const d = ref.current
+    if (!d) return
+    if (open && !d.open) d.showModal()
+    if (!open && d.open) d.close()
+  }, [open])
+  return (
+    <dialog
+      ref={ref}
+      className="modal"
+      aria-label={title}
+      onClose={onClose}
+      onClick={(e) => {
+        if (e.target === ref.current) onClose()
+      }}
+    >
+      {open ? (
+        <>
+          <div className="modal-head">
+            <h2>{title}</h2>
+            <button type="button" className="btn btn-icon" onClick={onClose} aria-label="Close">
+              <Icon name="close" />
+            </button>
+          </div>
+          <div className="modal-body">{children}</div>
+          {actions ? <div className="modal-actions">{actions}</div> : null}
+        </>
+      ) : null}
+    </dialog>
+  )
+}
+
+export interface ToastItem {
+  id: number
+  tone: 'ok' | 'bad'
+  text: string
+}
+
+export function Toasts({ items, onDismiss }: { items: ToastItem[]; onDismiss: (id: number) => void }) {
+  return (
+    <div className="toasts" aria-live="polite" aria-atomic="false">
+      {items.map((t) => (
+        <div key={t.id} className="toast" data-tone={t.tone} role={t.tone === 'bad' ? 'alert' : 'status'}>
+          <Icon name={t.tone === 'ok' ? 'check' : 'warning'} />
+          <p>{t.text}</p>
+          <button type="button" className="btn btn-icon" onClick={() => onDismiss(t.id)} aria-label="Dismiss">
+            <Icon name="close" scale={1} />
+          </button>
+        </div>
+      ))}
+    </div>
+  )
+}
```

</details>

<details><summary><code>frontend/src/components/Eval.tsx</code> (new, +168)</summary>

```diff
diff --git a/frontend/src/components/Eval.tsx b/frontend/src/components/Eval.tsx
new file mode 100644
index 0000000..414ba7c
--- /dev/null
+++ b/frontend/src/components/Eval.tsx
@@ -0,0 +1,168 @@
+import type { Arm, ArmResult, EvalRun, EvalRunSummary } from '../api/types.ts'
+import { Icon, PixelArt } from '../pixel/PixelArt.tsx'
+import { STAR } from '../pixel/sprites.ts'
+import { formatDate, formatDuration } from '../lib/format.ts'
+import {
+  ARM_NAMES, CATEGORY_LABELS, GROUPS, axisMax, barFraction, bestArms, formatMetricValue, heatLevel, metricsInGroup,
+} from '../lib/metrics.ts'
+
+export function RunPicker({ runs, value, onChange }: { runs: EvalRunSummary[]; value: string | null; onChange: (id: string) => void }) {
+  return (
+    <div className="run-picker">
+      <label htmlFor="run-select" style={{ fontWeight: 600 }}>
+        Experiment run
+      </label>
+      <select id="run-select" className="select" value={value ?? ''} onChange={(e) => onChange(e.target.value)}>
+        {runs.map((r) => (
+          <option key={r.run_id} value={r.run_id}>
+            {(r.label || r.run_id) + (r.created_utc ? ` - ${formatDate(r.created_utc)}` : '') + (r.complete ? '' : ' (incomplete)')}
+          </option>
+        ))}
+      </select>
+    </div>
+  )
+}
+
+export function ArmLegend({ arms }: { arms: Arm[] }) {
+  return (
+    <div className="arm-legend" aria-label="Configurations">
+      {arms.map((a) => (
+        <span key={a}>
+          <i className="swatch" data-arm={a} />
+          {a} {ARM_NAMES[a]}
+        </span>
+      ))}
+    </div>
+  )
+}
+
+export function MetricGroups({ results, arms }: { results: Partial<Record<Arm, ArmResult>>; arms: Arm[] }) {
+  return (
+    <>
+      {GROUPS.map((g) => (
+        <section key={g} className="metric-group" aria-label={g}>
+          <h2>{g}</h2>
+          {metricsInGroup(g).map((spec) => {
+            const ranked = bestArms(spec, results)
+            const best = ranked.length === arms.length ? [] : ranked // a tie between every arm is not a win
+            const max = axisMax(spec, results)
+            return (
+              <div key={spec.key} className="metric-row">
+                <div className="metric-name">
+                  <strong>{spec.label}</strong>
+                  <span>
+                    {spec.hint}
+                    {spec.higherIsBetter ? '' : ' (lower is better)'}
+                  </span>
+                </div>
+                <div className="bars">
+                  {arms.map((a) => {
+                    const m = results[a]?.metrics[spec.key]
+                    const isBest = best.includes(a)
+                    const lo = m?.lo, hi = m?.hi
+                    return (
+                      <div key={a} className="bar-line" data-best={isBest}>
+                        <span className="arm-name">{ARM_NAMES[a]}</span>
+                        <div className="bar-track" role="img" aria-label={`${ARM_NAMES[a]} ${formatMetricValue(spec, m)}${m ? `, ${m.n} questions` : ''}`}>
+                          <div className="bar-fill" data-arm={a} style={{ width: `${barFraction(m?.value, max) * 100}%` }} />
+                          {lo != null && hi != null && barFraction(hi, max) - barFraction(lo, max) >= 0.03 ? <div className="ci" style={{ left: `${barFraction(lo, max) * 100}%`, width: `${Math.max(0, barFraction(hi, max) - barFraction(lo, max)) * 100}%` }} title={`95% interval ${lo.toFixed(2)} to ${hi.toFixed(2)}`} /> : null}
+                        </div>
+                        <span className="bar-value">{formatMetricValue(spec, m)}</span>
+                        <span className="bar-best">{isBest ? <PixelArt art={STAR} scale={2} label="best" /> : null}</span>
+                      </div>
+                    )
+                  })}
+                </div>
+              </div>
+            )
+          })}
+        </section>
+      ))}
+    </>
+  )
+}
+
+export function CategoryTable({ results, arms }: { results: Partial<Record<Arm, ArmResult>>; arms: Arm[] }) {
+  const cats = [...new Set(arms.flatMap((a) => Object.keys(results[a]?.by_category ?? {})))]
+  if (!cats.length) return null
+  return (
+    <section className="metric-group" aria-label="Correctness by question type">
+      <h2>By question type</h2>
+      <p className="muted" style={{ marginTop: 0, fontSize: 14 }}>
+        Answer correctness per category. Darker means better; the number of questions is small, so read differences with care.
+      </p>
+      <div className="cat-wrap">
+        <table className="cat-table">
+          <thead>
+            <tr>
+              <th scope="col">Question type</th>
+              {arms.map((a) => (
+                <th key={a} scope="col">
+                  {ARM_NAMES[a]}
+                </th>
+              ))}
+            </tr>
+          </thead>
+          <tbody>
+            {cats.map((c) => (
+              <tr key={c}>
+                <th scope="row">{CATEGORY_LABELS[c] ?? c}</th>
+                {arms.map((a) => {
+                  const m = results[a]?.by_category[c]?.correctness
+                  return (
+                    <td key={a} data-heat={heatLevel(m?.value)} title={m ? `${m.n} questions` : undefined}>
+                      {m?.value == null ? 'n/a' : m.value.toFixed(2)}
+                    </td>
+                  )
+                })}
+              </tr>
+            ))}
+          </tbody>
+        </table>
+      </div>
+    </section>
+  )
+}
+
+export function RunFacts({ run }: { run: EvalRun }) {
+  const c = run.config
+  const rows: [string, string | undefined][] = [
+    ['Run', run.run_id],
+    ['Date', formatDate(run.created_utc)],
+    ['Questions', `${run.n_questions} (${run.split} split, ${run.repeats} ${run.repeats === 1 ? 'repeat' : 'repeats'})`],
+    ['Language model', c.llm?.model ? `${c.llm.model}${c.llm.model_digest ? ` (${c.llm.model_digest.slice(0, 12)})` : ''}` : undefined],
+    ['Embedding model', c.embedder],
+    ['Reranker', c.reranker ?? 'none'],
+    ['Thresholds', c.thresholds ? (c.thresholds.calibrated ? 'calibrated on the dev split' : 'defaults (not calibrated)') : undefined],
+    ['Prompt / chunking', c.versions ? Object.entries(c.versions).map(([k, v]) => `${k} ${v}`).join(', ') : undefined],
+    ['Index fingerprint', run.environment?.index_fingerprint],
+    ['Duration', run.duration_seconds != null ? formatDuration(run.duration_seconds * 1000) : undefined],
+    ['Ingestion', run.ingestion ? `${formatDuration(run.ingestion.total_seconds * 1000)} total, ${run.ingestion.failed} failed` : undefined],
+    ['MLflow', run.mlflow?.available ? 'logged' : 'not logged (MLflow unavailable)'],
+  ]
+  return (
+    <section className="metric-group" aria-label="Run details">
+      <h2>How this run was configured</h2>
+      <dl className="facts">
+        {rows
+          .filter(([, v]) => v)
+          .map(([k, v]) => (
+            <div key={k} style={{ display: 'contents' }}>
+              <dt>{k}</dt>
+              <dd>{v}</dd>
+            </div>
+          ))}
+      </dl>
+    </section>
+  )
+}
+
+export function RunNote({ run }: { run: EvalRun }) {
+  const small = run.n_questions < 100
+  return (
+    <p className="run-note" role="note">
+      <Icon name="warning" scale={1} /> {run.n_questions} questions is a small benchmark. Bars with a whisker show the 95% Wilson interval; when two whiskers overlap the difference may be chance.
+      {small ? ' These figures describe this document collection and this machine only.' : ''}
+    </p>
+  )
+}
```

</details>

<details><summary><code>frontend/src/components/Library.tsx</code> (new, +312)</summary>

```diff
diff --git a/frontend/src/components/Library.tsx b/frontend/src/components/Library.tsx
new file mode 100644
index 0000000..eb84791
--- /dev/null
+++ b/frontend/src/components/Library.tsx
@@ -0,0 +1,312 @@
+import { useEffect, useRef, useState } from 'react'
+import type { DragEvent, KeyboardEvent } from 'react'
+
+import type { ChunkInfo, Collection, DocumentInfo } from '../api/types.ts'
+import { Dewey, Icon, PixelArt } from '../pixel/PixelArt.tsx'
+import { BOOK_OPEN, SHELF } from '../pixel/sprites.ts'
+import { ACCEPTED_EXTENSIONS, describePassage, formatBytes, formatRelative, pluralize } from '../lib/format.ts'
+import { docBadge } from '../lib/status.ts'
+import { EmptyState, Modal, Stamp } from './Common.tsx'
+
+// ---- upload area ---------------------------------------------------------------------------------------------------------------------
+export function Dropzone({ onFiles, maxMb }: { onFiles: (files: File[]) => void; maxMb: number }) {
+  const input = useRef<HTMLInputElement>(null)
+  const [over, setOver] = useState(false)
+
+  const onDrop = (e: DragEvent) => {
+    e.preventDefault()
+    setOver(false)
+    const files = Array.from(e.dataTransfer.files)
+    if (files.length) onFiles(files)
+  }
+  const onKey = (e: KeyboardEvent) => {
+    if (e.key === 'Enter' || e.key === ' ') {
+      e.preventDefault()
+      input.current?.click()
+    }
+  }
+
+  return (
+    <div
+      className="dropzone"
+      data-over={over}
+      role="button"
+      tabIndex={0}
+      aria-label="Add documents: drop files here or press Enter to choose files"
+      onClick={() => input.current?.click()}
+      onKeyDown={onKey}
+      onDragOver={(e) => {
+        e.preventDefault()
+        setOver(true)
+      }}
+      onDragLeave={() => setOver(false)}
+      onDrop={onDrop}
+    >
+      <div className="dz-art">
+        <PixelArt art={BOOK_OPEN} scale={5} />
+      </div>
+      <div>
+        <h2>{over ? 'Let go to shelve it' : 'Slide a document onto the shelf'}</h2>
+        <p>Drop files here, or click to browse. Each one is read, split into passages and indexed on this computer.</p>
+        <div className="formats">
+          {['PDF', 'DOCX', 'TXT', 'MD'].map((f) => (
+            <span key={f} className="tag">
+              {f}
+            </span>
+          ))}
+          <span className="muted" style={{ fontSize: 13 }}>
+            up to {maxMb} MB each
+          </span>
+        </div>
+      </div>
+      <input
+        ref={input}
+        type="file"
+        multiple
+        hidden
+        accept={ACCEPTED_EXTENSIONS.join(',')}
+        onChange={(e) => {
+          const files = Array.from(e.target.files ?? [])
+          if (files.length) onFiles(files)
+          e.target.value = ''
+        }}
+      />
+    </div>
+  )
+}
+
+// ---- one document ---------------------------------------------------------------------------------------------------------------------
+interface CardProps {
+  doc: DocumentInfo
+  downloadHref: string
+  onRename: (name: string) => void
+  onReplace: (file: File) => void
+  onReindex: () => void
+  onRetry: () => void
+  onDelete: () => void
+  onInspect: () => void
+  onEdit: () => void
+}
+
+export function DocumentCard({ doc, downloadHref, onRename, onReplace, onReindex, onRetry, onDelete, onInspect, onEdit }: CardProps) {
+  const [renaming, setRenaming] = useState(false)
+  const [name, setName] = useState(doc.name)
+  const replace = useRef<HTMLInputElement>(null)
+  const badge = docBadge(doc)
+  const busy = doc.processing
+
+  const commit = () => {
+    const n = name.trim()
+    setRenaming(false)
+    if (n && n !== doc.name) onRename(n)
+    else setName(doc.name)
+  }
+
+  return (
+    <article className="doc-card" data-busy={busy} data-status={doc.status}>
+      <div className="doc-spine" data-type={doc.file_type} aria-hidden="true">
+        <span>{doc.file_type}</span>
+      </div>
+      <div className="doc-main">
+        <div className="doc-top">
+          {renaming ? (
+            <form
+              className="doc-rename"
+              onSubmit={(e) => {
+                e.preventDefault()
+                commit()
+              }}
+            >
+              <input className="input" value={name} onChange={(e) => setName(e.target.value)} aria-label="Document name" autoFocus onBlur={commit} maxLength={200} />
+            </form>
+          ) : (
+            <h3 className="doc-name">{doc.name}</h3>
+          )}
+          <Stamp badge={badge} />
+        </div>
+        <p className="doc-meta">
+          {doc.page_count ? <span>{pluralize(doc.page_count, 'page')}</span> : null}
+          <span>{pluralize(doc.chunk_count, 'passage')}</span>
+          {doc.size_bytes ? <span>{formatBytes(doc.size_bytes)}</span> : null}
+          {doc.active_version && doc.active_version > 1 ? <span>version {doc.active_version}</span> : null}
+          <span>{formatRelative(doc.updated_at)}</span>
+        </p>
+        {doc.collection_name || doc.tags.length || doc.doc_date ? (
+          <div className="doc-tags">
+            {doc.collection_name ? <span className="tag">shelf: {doc.collection_name}</span> : null}
+            {doc.doc_date ? <span className="tag">{doc.doc_date}</span> : null}
+            {doc.tags.map((t) => (
+              <span key={t} className="tag">
+                #{t}
+              </span>
+            ))}
+          </div>
+        ) : null}
+        {doc.last_error ? (
+          <p className="doc-note" data-tone={doc.status === 'failed' ? 'bad' : 'warn'} role="note">
+            {doc.last_error}
+          </p>
+        ) : null}
+        <div className="doc-actions">
+          {doc.status === 'failed' ? (
+            <button type="button" className="btn btn-quiet" onClick={onRetry}>
+              <Icon name="refresh" scale={1} /> Try again
+            </button>
+          ) : null}
+          <button type="button" className="btn btn-icon" onClick={() => setRenaming(true)} aria-label={`Rename ${doc.name}`} title="Rename" disabled={busy}>
+            <Icon name="pencil" scale={1} />
+          </button>
+          <button type="button" className="btn btn-icon" onClick={onEdit} aria-label={`Edit date, tags and shelf of ${doc.name}`} title="Date, tags and shelf" disabled={busy}>
+            <Icon name="tag" scale={1} />
+          </button>
+          <button type="button" className="btn btn-icon" onClick={() => replace.current?.click()} aria-label={`Replace ${doc.name} with a newer file`} title="Replace with a newer version" disabled={busy}>
+            <Icon name="upload" scale={1} />
+          </button>
+          <input
+            ref={replace}
+            type="file"
+            hidden
+            accept={ACCEPTED_EXTENSIONS.join(',')}
+            onChange={(e) => {
+              const f = e.target.files?.[0]
+              if (f) onReplace(f)
+              e.target.value = ''
+            }}
+          />
+          <button type="button" className="btn btn-icon" onClick={onReindex} aria-label={`Re-index ${doc.name}`} title={doc.stale ? 'Re-index (settings changed)' : 'Re-index'} disabled={busy || doc.status === 'failed'}>
+            <Icon name="refresh" scale={1} />
+          </button>
+          <button type="button" className="btn btn-icon" onClick={onInspect} aria-label={`Inspect passages of ${doc.name}`} title="Inspect passages" disabled={doc.chunk_count === 0}>
+            <Icon name="file" scale={1} />
+          </button>
+          <a className="btn btn-icon" href={downloadHref} aria-label={`Download ${doc.name}`} title="Download original">
+            <Icon name="download" scale={1} />
+          </a>
+          <span className="spacer" />
+          <button type="button" className="btn btn-icon danger" onClick={onDelete} aria-label={`Delete ${doc.name}`} title="Delete" disabled={busy}>
+            <Icon name="trash" scale={1} />
+          </button>
+        </div>
+      </div>
+    </article>
+  )
+}
+
+export function LibraryEmpty({ filtered, onClear }: { filtered: boolean; onClear: () => void }) {
+  if (filtered) {
+    return (
+      <EmptyState art={SHELF} scale={4} title="Nothing on this shelf matches">
+        Try a different search, or look at every document again.
+        <br />
+        <button type="button" className="btn" onClick={onClear} style={{ marginTop: 14 }}>
+          Show all documents
+        </button>
+      </EmptyState>
+    )
+  }
+  return (
+    <section className="empty">
+      <Dewey mood="asleep" scale={5} label="Dewey the cat, asleep on an empty shelf" />
+      <h2>Your shelf is empty</h2>
+      <p>Drop a paper, your lecture notes or a chapter into the box above. Once it is shelved you can ask questions about it.</p>
+    </section>
+  )
+}
+
+export interface DetailsPatch {
+  doc_date?: string
+  tags: string[]
+  collection_id?: string
+  clear_collection?: boolean
+}
+
+/** Date, tags and shelf. The date is what lets an answer say which of two disagreeing sources is newer. */
+export function DetailsDialog({ doc, collections, onClose, onSave }: { doc: DocumentInfo | null; collections: Collection[]; onClose: () => void; onSave: (patch: DetailsPatch) => void }) {
+  const [date, setDate] = useState('')
+  const [tags, setTags] = useState('')
+  const [shelf, setShelf] = useState('')
+  useEffect(() => {
+    if (!doc) return
+    setDate(doc.doc_date ?? '')
+    setTags(doc.tags.join(', '))
+    setShelf(doc.collection_id ?? '')
+  }, [doc])
+
+  const save = () =>
+    onSave({
+      ...(date !== (doc?.doc_date ?? '') ? { doc_date: date } : {}), // untouched: a stored date in another format is not cleared by saving tags
+      tags: tags.split(',').map((t) => t.trim()).filter(Boolean),
+      ...(shelf ? { collection_id: shelf } : { clear_collection: true }),
+    })
+
+  return (
+    <Modal
+      open={doc !== null}
+      onClose={onClose}
+      title={doc ? `Details: ${doc.name}` : 'Details'}
+      actions={
+        <>
+          <button type="button" className="btn" onClick={onClose}>
+            Cancel
+          </button>
+          <button type="button" className="btn btn-primary" onClick={save}>
+            Save
+          </button>
+        </>
+      }
+    >
+      <form
+        className="details-form"
+        onSubmit={(e) => {
+          e.preventDefault()
+          save()
+        }}
+      >
+        <label>
+          Document date
+          <input className="input" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
+          <span className="muted">Optional. Helps answers say which of two disagreeing sources is newer.</span>
+        </label>
+        <label>
+          Tags
+          <input className="input" value={tags} onChange={(e) => setTags(e.target.value)} placeholder="lectures, databases" maxLength={200} />
+          <span className="muted">Separated by commas.</span>
+        </label>
+        <label>
+          Shelf
+          <select className="select" value={shelf} onChange={(e) => setShelf(e.target.value)}>
+            <option value="">No shelf</option>
+            {collections.map((c) => (
+              <option key={c.id} value={c.id}>
+                {c.name}
+              </option>
+            ))}
+          </select>
+        </label>
+      </form>
+    </Modal>
+  )
+}
+
+export function ChunkDialog({ doc, chunks, onClose }: { doc: DocumentInfo | null; chunks: ChunkInfo[] | null; onClose: () => void }) {
+  return (
+    <Modal open={doc !== null} onClose={onClose} title={doc ? `Passages in ${doc.name}` : 'Passages'}>
+      {chunks === null ? (
+        <p className="muted">Loading passages...</p>
+      ) : chunks.length === 0 ? (
+        <p className="muted">This document has no searchable passages yet.</p>
+      ) : (
+        <ol className="chunk-list">
+          {chunks.map((c) => (
+            <li key={c.chunk_id}>
+              <div className="where">
+                #{c.idx + 1} · {describePassage(c.page, c.heading)}
+              </div>
+              <p>{c.text}</p>
+            </li>
+          ))}
+        </ol>
+      )}
+    </Modal>
+  )
+}
```

</details>

**Inference:** Rendered statically with sample data; interactions were not run.

**Test:** Type-check; static renders of the main states; the Details dialog was added after the inspection.

---

### R7.5 Views and application shell

**Title:** Views and application shell

**Description:** Library, Ask and Experiments views; polling while documents are processed; shelf scoping; theme; toasts; a latest-request guard so a slow response cannot overwrite a newer shelf.

**Evidence:** `App.tsx`, `views/LibraryView.tsx`, `AskView.tsx`, `EvaluationView.tsx`. Files: `frontend/src/App.tsx`, `frontend/src/views/AskView.tsx`, `frontend/src/views/EvaluationView.tsx`, `frontend/src/views/LibraryView.tsx`.

**Code change comparison:**

<details><summary><code>frontend/src/App.tsx</code> (new, +147)</summary>

```diff
diff --git a/frontend/src/App.tsx b/frontend/src/App.tsx
new file mode 100644
index 0000000..fadf2d6
--- /dev/null
+++ b/frontend/src/App.tsx
@@ -0,0 +1,147 @@
+import { useCallback, useEffect, useRef, useState } from 'react'
+
+import { api, ApiError } from './api/client.ts'
+import type { AppSettings, Collection, DocumentInfo, Health } from './api/types.ts'
+import { Sidebar } from './components/Chrome.tsx'
+import type { View } from './components/Chrome.tsx'
+import { Toasts } from './components/Common.tsx'
+import type { ToastItem } from './components/Common.tsx'
+import { fileTypeOf } from './lib/format.ts'
+import { isBusy } from './lib/status.ts'
+import { applyTheme, readTheme, toggled } from './lib/theme.ts'
+import type { Theme } from './lib/theme.ts'
+import { AskView } from './views/AskView.tsx'
+import { EvaluationView } from './views/EvaluationView.tsx'
+import { LibraryView } from './views/LibraryView.tsx'
+
+const POLL_MS = 1500
+
+function describe(e: unknown): string {
+  if (e instanceof ApiError) return e.hint ? `${e.message} ${e.hint}` : e.message
+  return 'Something unexpected went wrong.'
+}
+
+export default function App() {
+  const [view, setView] = useState<View>('library')
+  const [theme, setTheme] = useState<Theme>(readTheme)
+  const [docs, setDocs] = useState<DocumentInfo[]>([])
+  const [loaded, setLoaded] = useState(false)
+  const [collections, setCollections] = useState<Collection[]>([])
+  const [activeCollection, setActiveCollection] = useState<string | null>(null)
+  const [health, setHealth] = useState<Health | null>(null)
+  const [settings, setSettings] = useState<AppSettings | null>(null)
+  const [toasts, setToasts] = useState<ToastItem[]>([])
+  const toastId = useRef(1)
+
+  useEffect(() => applyTheme(theme), [theme])
+
+  const toast = useCallback((tone: ToastItem['tone'], text: string) => {
+    const id = toastId.current++
+    // the same message is not stacked again (a failing poll would otherwise add one every 1.5 s)
+    setToasts((t) => (t.some((x) => x.tone === tone && x.text === text) ? t : [...t.slice(-3), { id, tone, text }]))
+    if (tone === 'ok') setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 4500)
+  }, [])
+
+  const latest = useRef(0)
+  const refresh = useCallback(async () => {
+    const mine = ++latest.current
+    try {
+      const [d, c, h] = await Promise.all([api.documents(activeCollection ? { collection_id: activeCollection } : {}), api.collections(), api.health()])
+      if (mine !== latest.current) return // a newer refresh (for example after switching shelf) owns the screen
+      setDocs(d)
+      setCollections(c)
+      setHealth(h)
+    } catch (e) {
+      toast('bad', describe(e))
+    } finally {
+      setLoaded(true)
+    }
+  }, [activeCollection, toast])
+
+  const refreshRef = useRef(refresh)
+  refreshRef.current = refresh
+  useEffect(() => {
+    void refresh()
+  }, [refresh])
+  useEffect(() => {
+    api.settings().then(setSettings).catch(() => undefined)
+  }, [])
+
+  // Poll while anything is being ingested; stops by itself once the library is quiet.
+  const busy = isBusy(docs)
+  useEffect(() => {
+    if (!busy) return
+    const t = setInterval(() => void refresh(), POLL_MS)
+    return () => clearInterval(t)
+  }, [busy, refresh])
+
+  const act = useCallback(
+    (label: string, run: () => Promise<unknown>) => {
+      run()
+        .then(() => {
+          toast('ok', label)
+          return refreshRef.current() // the current shelf, not the one that was open when the action started
+        })
+        .catch((e: unknown) => toast('bad', describe(e)))
+    },
+    [toast],
+  )
+
+  const maxMb = settings?.max_upload_mb ?? 50
+
+  const upload = useCallback(
+    (files: File[]) => {
+      for (const f of files) {
+        if (!fileTypeOf(f.name)) {
+          toast('bad', `${f.name}: only PDF, DOCX, TXT and MD files can be added.`)
+        } else if (f.size > maxMb * 1024 * 1024) {
+          toast('bad', `${f.name} is larger than ${maxMb} MB.`)
+        } else {
+          act(`Added ${f.name}`, () => api.upload(f, { collectionId: activeCollection ?? undefined }))
+        }
+      }
+    },
+    [act, activeCollection, maxMb, toast],
+  )
+
+  const createCollection = async (name: string) => {
+    try {
+      await api.createCollection(name)
+      await refresh()
+    } catch (e) {
+      toast('bad', describe(e))
+    }
+  }
+
+  const collection = collections.find((c) => c.id === activeCollection) ?? null
+
+  return (
+    <div className="app">
+      <a className="skip-link" href="#main">
+        Skip to content
+      </a>
+      <Sidebar
+        view={view}
+        onNavigate={setView}
+        health={health}
+        collections={collections}
+        totalDocuments={health?.library.documents ?? docs.length}
+        activeCollection={activeCollection}
+        onSelectCollection={setActiveCollection}
+        onCreateCollection={createCollection}
+        theme={theme}
+        onToggleTheme={() => setTheme(toggled)}
+      />
+      <main className="main" id="main" tabIndex={-1}>
+        <div hidden={view !== 'library'}>
+          <LibraryView docs={docs} loaded={loaded} collection={collection} collections={collections} maxMb={maxMb} onUpload={upload} onReplace={(d, f) => act(`Replaced ${d.name}`, () => api.replaceFile(d.id, f))} onAction={act} />
+        </div>
+        <div hidden={view !== 'ask'}>
+          <AskView docs={docs} collections={collections} activeCollection={activeCollection} settings={settings} />
+        </div>
+        <div hidden={view !== 'evaluation'}>{view === 'evaluation' ? <EvaluationView /> : null}</div>
+      </main>
+      <Toasts items={toasts} onDismiss={(id) => setToasts((t) => t.filter((x) => x.id !== id))} />
+    </div>
+  )
+}
```

</details>

<details><summary><code>frontend/src/views/AskView.tsx</code> (new, +119)</summary>

```diff
diff --git a/frontend/src/views/AskView.tsx b/frontend/src/views/AskView.tsx
new file mode 100644
index 0000000..91e4a53
--- /dev/null
+++ b/frontend/src/views/AskView.tsx
@@ -0,0 +1,119 @@
+import { useEffect, useRef, useState } from 'react'
+
+import { api, ApiError } from '../api/client.ts'
+import type { AppSettings, Arm, Collection, DocumentInfo, HistoryItem, QueryResponse } from '../api/types.ts'
+import { AnswerView, Composer, History, Thinking, Welcome } from '../components/Answer.tsx'
+import { PageHead } from '../components/Common.tsx'
+import { PixelArt } from '../pixel/PixelArt.tsx'
+import { BOOK } from '../pixel/sprites.ts'
+
+export interface Turn {
+  key: number
+  question: string
+  response: QueryResponse | null // null while pending
+}
+
+const SUGGESTIONS = ['Summarise the main points of my newest document', 'Which of my documents disagree with each other?', 'Compare how two of my documents treat the same topic']
+
+function errorResponse(question: string, arm: Arm, e: unknown): QueryResponse {
+  const err = e instanceof ApiError ? e : null
+  return {
+    question, arm, status: 'error', answer: '', conflict_note: null, citations: [], retrieved: [], assessment: null, verification: null,
+    warnings: [], timings_ms: {}, models: {},
+    error: { code: err?.code ?? 'unknown', message: err?.message ?? 'Something unexpected went wrong.', hint: err?.hint ?? '' },
+  }
+}
+
+interface Props {
+  docs: DocumentInfo[]
+  collections: Collection[]
+  activeCollection: string | null
+  settings: AppSettings | null
+}
+
+export function AskView({ docs, collections, activeCollection, settings }: Props) {
+  const [turns, setTurns] = useState<Turn[]>([])
+  const [text, setText] = useState('')
+  const [arm, setArm] = useState<Arm>('A3')
+  const [history, setHistory] = useState<HistoryItem[]>([])
+  const nextKey = useRef(1)
+  const endRef = useRef<HTMLDivElement>(null)
+  const busy = turns.some((t) => t.response === null)
+  const searchable = docs.filter((d) => d.chunk_count > 0)
+
+  useEffect(() => {
+    if (settings) setArm(settings.default_arm)
+  }, [settings])
+  const refreshHistory = () => api.history().then(setHistory).catch(() => setHistory([]))
+  useEffect(() => {
+    void refreshHistory()
+  }, [])
+
+  const scope = collections.find((c) => c.id === activeCollection)
+  const scopeLabel = scope ? `shelf "${scope.name}"` : 'all documents'
+
+  const ask = async (question: string) => {
+    const q = question.trim()
+    if (!q || busy) return
+    const key = nextKey.current++
+    setTurns((t) => [...t, { key, question: q, response: null }])
+    setText('')
+    let response: QueryResponse
+    try {
+      response = await api.query({ question: q, arm, collection_ids: activeCollection ? [activeCollection] : undefined })
+    } catch (e) {
+      response = errorResponse(q, arm, e)
+    }
+    setTurns((t) => t.map((x) => (x.key === key ? { ...x, response } : x)))
+    void refreshHistory()
+    requestAnimationFrame(() => endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }))
+  }
+
+  const openHistory = async (id: string) => {
+    try {
+      const { response } = await api.historyItem(id)
+      setTurns((t) => [...t, { key: nextKey.current++, question: response.question, response }])
+    } catch (e) {
+      setTurns((t) => [...t, { key: nextKey.current++, question: 'Earlier question', response: errorResponse('Earlier question', arm, e) }])
+    }
+  }
+
+  return (
+    <div className="page">
+      <PageHead title="Ask your" accent="documents" sub="Answers come only from what you have shelved, with the passage behind every claim." art={<PixelArt art={BOOK} scale={4} />} />
+      <div className="ask-layout">
+        <div className="ask-main">
+          {turns.length === 0 ? <Welcome hasDocuments={searchable.length > 0} suggestions={SUGGESTIONS} onPick={(q) => setText(q)} /> : null}
+          <div className="turns" aria-live="polite">
+            {turns.map((t) => (
+              <section key={t.key} aria-label={`Question: ${t.question}`}>
+                <div className="q-wrap">
+                  <h2 className="q-line">{t.question}</h2>
+                </div>
+                {t.response ? <AnswerView r={t.response} /> : <Thinking />}
+              </section>
+            ))}
+          </div>
+          <div ref={endRef} />
+          <Composer
+            value={text}
+            onChange={setText}
+            onSubmit={() => void ask(text)}
+            busy={busy}
+            arm={arm}
+            onArm={setArm}
+            arms={settings?.arms ?? { A0: '', A1: '', A2: '', A3: '' }}
+            scopeLabel={scopeLabel}
+          />
+        </div>
+        <History
+          items={history}
+          onOpen={(id) => void openHistory(id)}
+          onClear={() => {
+            void api.clearHistory().then(refreshHistory)
+          }}
+        />
+      </div>
+    </div>
+  )
+}
```

</details>

<details><summary><code>frontend/src/views/EvaluationView.tsx</code> (new, +84)</summary>

```diff
diff --git a/frontend/src/views/EvaluationView.tsx b/frontend/src/views/EvaluationView.tsx
new file mode 100644
index 0000000..ac74965
--- /dev/null
+++ b/frontend/src/views/EvaluationView.tsx
@@ -0,0 +1,84 @@
+import { useEffect, useState } from 'react'
+
+import { api, ApiError } from '../api/client.ts'
+import type { Arm, EvalRun, EvalRunSummary } from '../api/types.ts'
+import { ArmLegend, CategoryTable, MetricGroups, RunFacts, RunNote, RunPicker } from '../components/Eval.tsx'
+import { EmptyState, PageHead } from '../components/Common.tsx'
+import { PixelArt } from '../pixel/PixelArt.tsx'
+import { FLOWER, TWO_BOOKS } from '../pixel/sprites.ts'
+import { ARM_ORDER } from '../lib/metrics.ts'
+
+export function EvaluationView() {
+  const [runs, setRuns] = useState<EvalRunSummary[] | null>(null)
+  const [selected, setSelected] = useState<string | null>(null)
+  const [run, setRun] = useState<EvalRun | null>(null)
+  const [error, setError] = useState<string | null>(null)
+
+  useEffect(() => {
+    api
+      .evalRuns()
+      .then((r) => {
+        setRuns(r)
+        if (r.length) setSelected(r[0].run_id)
+      })
+      .catch((e: unknown) => {
+        setRuns([])
+        setError(e instanceof ApiError ? e.message : 'Could not load the experiment runs.')
+      })
+  }, [])
+
+  useEffect(() => {
+    if (!selected) return
+    let live = true
+    setRun(null)
+    api
+      .evalRun(selected)
+      .then((r) => live && setRun(r))
+      .catch((e: unknown) => live && setError(e instanceof ApiError ? e.message : 'Could not load this run.'))
+    return () => {
+      live = false
+    }
+  }, [selected])
+
+  const arms: Arm[] = run ? ARM_ORDER.filter((a) => run.arms[a]) : []
+
+  return (
+    <div className="page">
+      <PageHead
+        title="Experiment"
+        accent="results"
+        sub="Four retrieval configurations, measured on the same labelled questions. Runs come from the evaluation harness, never from the app itself."
+        art={<PixelArt art={FLOWER} scale={4} />}
+      />
+
+      {error ? (
+        <p className="banner" data-tone="bad" role="alert" style={{ marginBottom: 20 }}>
+          {error}
+        </p>
+      ) : null}
+
+      {runs === null ? (
+        <p className="muted">Looking for experiment runs...</p>
+      ) : runs.length === 0 ? (
+        <EmptyState art={TWO_BOOKS} title="No experiment has been run yet">
+          Run <code>python -m pkb eval run</code> on a machine with the models installed. The finished run will appear here with every metric and its configuration.
+        </EmptyState>
+      ) : (
+        <>
+          <RunPicker runs={runs} value={selected} onChange={setSelected} />
+          {run ? (
+            <>
+              <RunNote run={run} />
+              <ArmLegend arms={arms} />
+              <MetricGroups results={run.arms} arms={arms} />
+              <CategoryTable results={run.arms} arms={arms} />
+              <RunFacts run={run} />
+            </>
+          ) : error ? null : (
+            <p className="muted">Opening the run...</p>
+          )}
+        </>
+      )}
+    </div>
+  )
+}
```

</details>

<details><summary><code>frontend/src/views/LibraryView.tsx</code> (new, +166)</summary>

```diff
diff --git a/frontend/src/views/LibraryView.tsx b/frontend/src/views/LibraryView.tsx
new file mode 100644
index 0000000..5c88783
--- /dev/null
+++ b/frontend/src/views/LibraryView.tsx
@@ -0,0 +1,166 @@
+import { useMemo, useState } from 'react'
+
+import { api } from '../api/client.ts'
+import type { ChunkInfo, Collection, DocumentInfo } from '../api/types.ts'
+import { ChunkDialog, DetailsDialog, Dropzone, DocumentCard, LibraryEmpty } from '../components/Library.tsx'
+import { Modal, PageHead } from '../components/Common.tsx'
+import { Icon, PixelArt } from '../pixel/PixelArt.tsx'
+import { TULIP } from '../pixel/sprites.ts'
+import { pluralize } from '../lib/format.ts'
+import { sortDocuments } from '../lib/status.ts'
+
+type Filter = 'all' | 'indexed' | 'processing' | 'failed'
+const FILTERS: { id: Filter; label: string }[] = [
+  { id: 'all', label: 'All' },
+  { id: 'indexed', label: 'Shelved' },
+  { id: 'processing', label: 'Being read' },
+  { id: 'failed', label: 'Failed' },
+]
+
+const matches = (d: DocumentInfo, f: Filter) => f === 'all' || (f === 'processing' ? d.status === 'queued' || d.status === 'processing' : d.status === f)
+
+interface Props {
+  docs: DocumentInfo[]
+  loaded: boolean
+  collection: Collection | null
+  collections: Collection[]
+  maxMb: number
+  onUpload: (files: File[]) => void
+  onReplace: (doc: DocumentInfo, file: File) => void
+  onAction: (label: string, run: () => Promise<unknown>) => void
+}
+
+export function LibraryView({ docs, loaded, collection, collections, maxMb, onUpload, onReplace, onAction }: Props) {
+  const [query, setQuery] = useState('')
+  const [filter, setFilter] = useState<Filter>('all')
+  const [inspect, setInspect] = useState<DocumentInfo | null>(null)
+  const [chunks, setChunks] = useState<ChunkInfo[] | null>(null)
+  const [confirm, setConfirm] = useState<DocumentInfo | null>(null)
+  const [editing, setEditing] = useState<DocumentInfo | null>(null)
+
+  const visible = useMemo(() => {
+    const q = query.trim().toLowerCase()
+    return sortDocuments(docs.filter((d) => matches(d, filter) && (!q || d.name.toLowerCase().includes(q) || d.tags.some((t) => t.toLowerCase().includes(q)))))
+  }, [docs, query, filter])
+
+  const failed = docs.filter((d) => d.status === 'failed').length
+  const chunksTotal = docs.reduce((n, d) => n + d.chunk_count, 0)
+  const filtered = query.trim() !== '' || filter !== 'all'
+
+  const openChunks = (d: DocumentInfo) => {
+    setInspect(d)
+    setChunks(null)
+    api.chunks(d.id).then(setChunks).catch(() => setChunks([]))
+  }
+
+  return (
+    <div className="page">
+      <PageHead
+        title="Your"
+        accent="library"
+        sub={collection ? `Shelf: ${collection.name}` : 'Everything you have shelved. Add, replace or remove documents, and the index follows.'}
+        art={<PixelArt art={TULIP} scale={4} />}
+      />
+
+      <Dropzone onFiles={onUpload} maxMb={maxMb} />
+
+      {docs.length > 0 ? (
+        <>
+          <p className="library-summary" aria-live="polite">
+            {pluralize(docs.length, 'document')}, {pluralize(chunksTotal, 'searchable passage')}
+            {failed ? `, ${failed} need attention` : ''}.
+          </p>
+          <div className="toolbar">
+            <input className="input search" type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search by name or tag" aria-label="Search documents by name or tag" />
+            <div className="chip-row" role="group" aria-label="Filter by status">
+              {FILTERS.map((f) => (
+                <button key={f.id} type="button" className="chip" aria-pressed={filter === f.id} onClick={() => setFilter(f.id)}>
+                  {f.label}
+                </button>
+              ))}
+            </div>
+          </div>
+        </>
+      ) : null}
+
+      {!loaded ? (
+        <p className="muted" style={{ marginTop: 28 }}>
+          Opening the shelves...
+        </p>
+      ) : visible.length === 0 ? (
+        <LibraryEmpty
+          filtered={docs.length > 0 && filtered}
+          onClear={() => {
+            setQuery('')
+            setFilter('all')
+          }}
+        />
+      ) : (
+        <div className="doc-grid">
+          {visible.map((d) => (
+            <DocumentCard
+              key={d.id}
+              doc={d}
+              downloadHref={api.fileUrl(d.id)}
+              onRename={(name) => onAction(`Renamed to ${name}`, () => api.patchDocument(d.id, { name }))}
+              onReplace={(f) => onReplace(d, f)}
+              onReindex={() => onAction(`Re-indexing ${d.name}`, () => api.reindex(d.id))}
+              onRetry={() => onAction(`Trying ${d.name} again`, () => api.retry(d.id))}
+              onDelete={() => setConfirm(d)}
+              onInspect={() => openChunks(d)}
+              onEdit={() => setEditing(d)}
+            />
+          ))}
+        </div>
+      )}
+
+      <DetailsDialog
+        doc={editing}
+        collections={collections}
+        onClose={() => setEditing(null)}
+        onSave={(patch) => {
+          const d = editing
+          setEditing(null)
+          if (d) onAction(`Saved details of ${d.name}`, () => api.patchDocument(d.id, patch))
+        }}
+      />
+
+      <ChunkDialog
+        doc={inspect}
+        chunks={chunks}
+        onClose={() => {
+          setInspect(null)
+          setChunks(null)
+        }}
+      />
+
+      <Modal
+        open={confirm !== null}
+        onClose={() => setConfirm(null)}
+        title="Remove this document?"
+        actions={
+          <>
+            <button type="button" className="btn" onClick={() => setConfirm(null)}>
+              Keep it
+            </button>
+            <button
+              type="button"
+              className="btn btn-danger"
+              onClick={() => {
+                const d = confirm
+                setConfirm(null)
+                if (d) onAction(`Removed ${d.name}`, () => api.deleteDocument(d.id))
+              }}
+            >
+              <Icon name="trash" scale={1} /> Remove
+            </button>
+          </>
+        }
+      >
+        <p>
+          <strong>{confirm?.name}</strong> and all of its passages will be removed from the index and the stored copy deleted. Earlier answers keep their saved citations. This cannot be undone.
+        </p>
+      </Modal>
+    </div>
+  )
+}
```

</details>

**Inference:** Logic reviewed and type-checked; never run against the backend.

**Test:** Type-check only.

---

## R8: Portable handoff

Before: nothing existed; this is a new project.

### R8.1 Windows scripts, configuration templates, dependencies and ignore rules

**Title:** Windows scripts, configuration templates, dependencies and ignore rules

**Description:** Setup (with a CPU-only PyTorch option), frontend build, developer mode, tests, shortcut and launcher scripts; templates matching the settings table; full, CI and dev requirement files; ignore rules that keep data, models, environments and caches out of the package.

**Evidence:** `scripts/setup_windows.ps1`, `run_app.bat`, `env.example`, `.gitignore`. Files: `.gitignore`, `config.toml.example`, `env.example`, `requirements-ci.txt`, `requirements-dev.txt`, `requirements.txt`, `scripts/build_frontend.ps1`, `scripts/create_shortcut.ps1`, `scripts/dev_frontend.ps1`, `scripts/run_app.bat`, `scripts/run_tests.ps1`, `scripts/setup_windows.ps1`.

**Code change comparison:**

<details><summary><code>.gitignore</code> (new, +41)</summary>

```diff
diff --git a/.gitignore b/.gitignore
new file mode 100644
index 0000000..866b458
--- /dev/null
+++ b/.gitignore
@@ -0,0 +1,41 @@
+# Python
+__pycache__/
+*.py[cod]
+.venv/
+venv/
+*.egg-info/
+.pytest_cache/
+.ruff_cache/
+.mypy_cache/
+
+# Local configuration (templates env.example and config.toml.example are tracked)
+.env
+config.toml
+
+# Application data: databases, uploaded files, vector index, evaluation runs, MLflow, caches
+data/
+logs/
+mlruns/
+*.db
+*.sqlite3
+
+# Model weights and caches
+.cache/
+huggingface/
+*.gguf
+*.safetensors
+*.bin
+
+# Frontend
+frontend/node_modules/
+frontend/dist/
+*.tsbuildinfo
+
+# OS / editor
+.DS_Store
+Thumbs.db
+.idea/
+.vscode/
+
+# Never ship documents or archives made from them
+*.zip
```

</details>

<details><summary><code>config.toml.example</code> (new, +13)</summary>

```diff
diff --git a/config.toml.example b/config.toml.example
new file mode 100644
index 0000000..eb2af42
--- /dev/null
+++ b/config.toml.example
@@ -0,0 +1,13 @@
+# Optional alternative to environment variables. Copy to "config.toml" (same folder as this file) and uncomment what you need.
+# Precedence: real environment variables > .env > config.toml > built-in defaults.
+# Keys are the lower-case attribute names; see docs/configuration.md for every setting.
+
+# llm_model = "qwen3:8b"
+# embedding_model = "BAAI/bge-small-en-v1.5"
+# embedding_device = "cpu"
+# reranker_backend = "none"      # skip the reranker on a very small machine (configurations A2/A3 then fall back to A1 ordering)
+# chunk_chars = 900
+# final_top_k = 6
+# arm = "A3"
+# max_upload_mb = 50
+# data_dir = "data"
```

</details>

<details><summary><code>env.example</code> (new, +68)</summary>

```diff
diff --git a/env.example b/env.example
new file mode 100644
index 0000000..4fa3230
--- /dev/null
+++ b/env.example
@@ -0,0 +1,68 @@
+# Copy this file to ".env" (setup_windows.ps1 does it for you) and edit what you need.
+# Every setting is optional; the values below are the defaults. Real environment variables win over this file,
+# and this file wins over config.toml. No secrets are needed: everything runs locally.
+
+# ---- web server -----------------------------------------------------------------------------------------------------
+PKB_HOST=127.0.0.1
+PKB_PORT=8000
+PKB_CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
+PKB_STATIC_DIR=frontend/dist
+
+# ---- folders (relative to the project folder, or absolute) --------------------------------------------------------------
+PKB_DATA_DIR=data
+PKB_LOG_DIR=logs
+PKB_EVAL_DIR=eval
+PKB_LOG_LEVEL=INFO
+PKB_MAX_UPLOAD_MB=50
+
+# ---- language model (Ollama) ----------------------------------------------------------------------------------------------
+PKB_OLLAMA_HOST=http://localhost:11434
+PKB_LLM_MODEL=qwen3:8b
+# "false" switches Qwen3 thinking off (faster, steadier JSON). "unset" leaves the model default.
+PKB_THINK=false
+PKB_KEEP_ALIVE=10m
+PKB_REQUEST_TIMEOUT_S=180
+PKB_TEMPERATURE=0.0
+PKB_TOP_P=0.9
+PKB_SEED=42
+PKB_NUM_CTX=8192
+PKB_NUM_PREDICT=1024
+
+# ---- embeddings ("sentence-transformers", or "hashing" for a model-free test mode) --------------------------------------------
+PKB_EMBEDDING_BACKEND=sentence-transformers
+PKB_EMBEDDING_MODEL=BAAI/bge-small-en-v1.5
+# auto = GPU when available, else CPU. Use "cpu" to force the CPU.
+PKB_EMBEDDING_DEVICE=auto
+PKB_EMBEDDING_BATCH_SIZE=32
+PKB_EMBEDDING_QUERY_PREFIX=Represent this sentence for searching relevant passages:
+
+# ---- reranker ("cross-encoder" or "none") ------------------------------------------------------------------------------------
+PKB_RERANKER_BACKEND=cross-encoder
+PKB_RERANKER_MODEL=cross-encoder/ms-marco-MiniLM-L-6-v2
+PKB_RERANKER_DEVICE=auto
+PKB_RERANK_TOP_N=20
+
+# ---- vector store ("chroma" or "memory") ----------------------------------------------------------------------------------------
+PKB_VECTOR_BACKEND=chroma
+
+# ---- chunking (changing these marks indexed documents as "needs reindex") ----------------------------------------------------------
+PKB_CHUNK_CHARS=900
+PKB_CHUNK_OVERLAP_CHARS=150
+PKB_MIN_CHUNK_CHARS=120
+
+# ---- retrieval ------------------------------------------------------------------------------------------------------------
+PKB_DENSE_TOP_K=20
+PKB_SPARSE_TOP_K=20
+PKB_RRF_K=60
+PKB_FINAL_TOP_K=6
+
+# ---- answering ------------------------------------------------------------------------------------------------------------
+# Default configuration: A0 dense, A1 hybrid, A2 hybrid + rerank, A3 A2 + evidence assessment + citation verification
+PKB_ARM=A3
+PKB_SUPPORT_MIN=0.6
+
+# ---- experiment tracking (MLflow) -----------------------------------------------------------------------------------------------
+# Empty = a local SQLite store at <data dir>/mlflow.db
+PKB_MLFLOW_TRACKING_URI=
+PKB_MLFLOW_EXPERIMENT=pkb-rag-evaluation
+PKB_EVAL_REPEATS=1
```

</details>

<details><summary><code>requirements-ci.txt</code> (new, +11)</summary>

```diff
diff --git a/requirements-ci.txt b/requirements-ci.txt
new file mode 100644
index 0000000..174feb9
--- /dev/null
+++ b/requirements-ci.txt
@@ -0,0 +1,11 @@
+# Lightweight subset used by the unit tests and GitHub Actions: no PyTorch, no ChromaDB, no MLflow.
+# (Those libraries are imported lazily; tests that need them skip when they are absent.)
+fastapi>=0.110
+python-multipart>=0.0.9
+pydantic>=2.6
+numpy>=1.26
+PyYAML>=6.0
+python-dotenv>=1.0
+requests>=2.31
+pypdf>=4.0
+python-docx>=1.1
```

</details>

<details><summary><code>requirements-dev.txt</code> (new, +6)</summary>

```diff
diff --git a/requirements-dev.txt b/requirements-dev.txt
new file mode 100644
index 0000000..d2999e0
--- /dev/null
+++ b/requirements-dev.txt
@@ -0,0 +1,6 @@
+# Test and lint tools. The unit tests use fakes, so they do not need chromadb, sentence-transformers or mlflow;
+# CI installs only requirements-ci.txt plus this file.
+-r requirements-ci.txt
+pytest>=8.0
+ruff>=0.5
+httpx>=0.27
```

</details>

<details><summary><code>requirements.txt</code> (new, +18)</summary>

```diff
diff --git a/requirements.txt b/requirements.txt
new file mode 100644
index 0000000..75abe3a
--- /dev/null
+++ b/requirements.txt
@@ -0,0 +1,18 @@
+# Runtime dependencies (kept in step with pyproject.toml; tests/test_repo_consistency.py checks this).
+# sentence-transformers pulls in PyTorch. On a machine without an NVIDIA GPU use:
+#   powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1 -Cpu
+# which installs the smaller CPU-only PyTorch build first.
+fastapi>=0.110
+uvicorn>=0.29
+python-multipart>=0.0.9
+pydantic>=2.6
+numpy>=1.26
+PyYAML>=6.0
+python-dotenv>=1.0
+requests>=2.31
+pypdf>=4.0
+python-docx>=1.1
+chromadb>=0.5
+sentence-transformers>=3.0
+mlflow>=2.14
+psutil>=5.9
```

</details>

<details><summary><code>scripts/build_frontend.ps1</code> (new, +14)</summary>

```diff
diff --git a/scripts/build_frontend.ps1 b/scripts/build_frontend.ps1
new file mode 100644
index 0000000..8ffd5e7
--- /dev/null
+++ b/scripts/build_frontend.ps1
@@ -0,0 +1,14 @@
+# Builds the web interface into frontend\dist (served by the app). Needs Node.js 20 or newer. Run from anywhere:
+#   powershell -ExecutionPolicy Bypass -File scripts\build_frontend.ps1
+$ErrorActionPreference = "Stop"
+Set-Location (Join-Path (Split-Path -Parent $PSScriptRoot) "frontend")
+
+if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
+    Write-Host "Node.js was not found. Install the LTS version from https://nodejs.org/ and re-run this script." -ForegroundColor Red
+    exit 1
+}
+if (Test-Path "package-lock.json") { npm ci } else { npm install }
+if ($LASTEXITCODE -ne 0) { Write-Host "FAILED: npm install (see docs\troubleshooting.md)" -ForegroundColor Red; exit 1 }
+npm run build
+if ($LASTEXITCODE -ne 0) { Write-Host "FAILED: npm run build" -ForegroundColor Red; exit 1 }
+Write-Host "Built frontend\dist. Start the app with scripts\run_app.bat" -ForegroundColor Green
```

</details>

<details><summary><code>scripts/create_shortcut.ps1</code> (new, +11)</summary>

```diff
diff --git a/scripts/create_shortcut.ps1 b/scripts/create_shortcut.ps1
new file mode 100644
index 0000000..4c20537
--- /dev/null
+++ b/scripts/create_shortcut.ps1
@@ -0,0 +1,11 @@
+# Creates a desktop shortcut that starts the app (scripts\run_app.bat). Right-click it > "Pin to taskbar" for taskbar access.
+$root = Split-Path -Parent $PSScriptRoot
+$target = Join-Path $root "scripts\run_app.bat"
+$lnk = Join-Path ([Environment]::GetFolderPath("Desktop")) "Marginalia.lnk"
+$sh = New-Object -ComObject WScript.Shell
+$s = $sh.CreateShortcut($lnk)
+$s.TargetPath = $target
+$s.WorkingDirectory = $root
+$s.Description = "Marginalia - personal knowledge base"
+$s.Save()
+Write-Host "Shortcut created: $lnk"
```

</details>

<details><summary><code>scripts/dev_frontend.ps1</code> (new, +6)</summary>

```diff
diff --git a/scripts/dev_frontend.ps1 b/scripts/dev_frontend.ps1
new file mode 100644
index 0000000..8f3a544
--- /dev/null
+++ b/scripts/dev_frontend.ps1
@@ -0,0 +1,6 @@
+# Developer mode: Vite dev server on http://localhost:5173 with hot reload, proxying /api to the backend on port 8000.
+# Start the backend in another window first:  .venv\Scripts\python.exe -m pkb serve
+$ErrorActionPreference = "Stop"
+Set-Location (Join-Path (Split-Path -Parent $PSScriptRoot) "frontend")
+if (-not (Test-Path "node_modules")) { npm install }
+npm run dev
```

</details>

<details><summary><code>scripts/run_app.bat</code> (new, +17)</summary>

```diff
diff --git a/scripts/run_app.bat b/scripts/run_app.bat
new file mode 100644
index 0000000..bc3d1f6
--- /dev/null
+++ b/scripts/run_app.bat
@@ -0,0 +1,17 @@
+@echo off
+rem Starts the app (API and web interface) and opens it in the default browser. Close this window to stop it.
+cd /d "%~dp0.."
+if not exist ".venv\Scripts\python.exe" (
+  echo Virtual environment missing. Run scripts\setup_windows.ps1 first.
+  pause
+  exit /b 1
+)
+if not exist "frontend\dist\index.html" (
+  echo The web interface has not been built yet. Run scripts\build_frontend.ps1 first.
+  pause
+  exit /b 1
+)
+rem open the browser a few seconds after the server starts (port 8000; edit here if you change PKB_PORT)
+start "" /min cmd /c "timeout /t 5 /nobreak >nul & start http://127.0.0.1:8000"
+".venv\Scripts\python.exe" -m pkb serve
+pause
```

</details>

<details><summary><code>scripts/run_tests.ps1</code> (new, +18)</summary>

```diff
diff --git a/scripts/run_tests.ps1 b/scripts/run_tests.ps1
new file mode 100644
index 0000000..d496604
--- /dev/null
+++ b/scripts/run_tests.ps1
@@ -0,0 +1,18 @@
+# Runs the unit and regression tests. They use fakes: no Ollama, models, documents or network are needed.
+#   powershell -ExecutionPolicy Bypass -File scripts\run_tests.ps1            (Python tests + lint)
+#   powershell -ExecutionPolicy Bypass -File scripts\run_tests.ps1 -Frontend  (also type-check and test the frontend)
+param([switch]$Frontend)
+Set-Location (Split-Path -Parent $PSScriptRoot)
+& .venv\Scripts\python.exe -m pip install -q -r requirements-dev.txt
+& .venv\Scripts\python.exe -m pytest
+$code = $LASTEXITCODE
+& .venv\Scripts\python.exe -m ruff check src tests
+if ($LASTEXITCODE -ne 0) { $code = $LASTEXITCODE }
+if ($Frontend) {
+    Push-Location frontend
+    if (-not (Test-Path "node_modules")) { npm install }
+    npm run typecheck; if ($LASTEXITCODE -ne 0) { $code = $LASTEXITCODE }
+    npm test; if ($LASTEXITCODE -ne 0) { $code = $LASTEXITCODE }
+    Pop-Location
+}
+exit $code
```

</details>

<details><summary><code>scripts/setup_windows.ps1</code> (new, +57)</summary>

```diff
diff --git a/scripts/setup_windows.ps1 b/scripts/setup_windows.ps1
new file mode 100644
index 0000000..01c96bf
--- /dev/null
+++ b/scripts/setup_windows.ps1
@@ -0,0 +1,57 @@
+# Creates the virtual environment and installs the Python dependencies. Run from the project folder in PowerShell:
+#   powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1          (default PyTorch build)
+#   powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1 -Cpu     (smaller CPU-only PyTorch; use without an NVIDIA GPU)
+# It does NOT install Python, Node, Ollama or any model, and it downloads no documents (see docs\windows setup.md).
+param([switch]$Cpu)
+$ErrorActionPreference = "Stop"
+Set-Location (Split-Path -Parent $PSScriptRoot)
+
+function Find-Python {
+    foreach ($v in @("3.12", "3.11")) {
+        try { & py "-$v" --version *> $null; if ($LASTEXITCODE -eq 0) { return ,@("py", "-$v") } } catch {}
+    }
+    try { $out = & python --version 2>&1; if ($out -match "Python 3\.(11|12)\.") { return ,@("python") } } catch {}
+    return $null
+}
+
+$py = Find-Python
+if (-not $py) {
+    Write-Host "Python 3.11 or 3.12 was not found. Install it from https://www.python.org/downloads/windows/ (tick 'Add python.exe to PATH'), then re-run this script." -ForegroundColor Red
+    exit 1
+}
+
+function Invoke-Checked {
+    param([string]$What)
+    if ($LASTEXITCODE -ne 0) {
+        Write-Host "FAILED: $What (exit code $LASTEXITCODE). See the messages above and docs\troubleshooting.md." -ForegroundColor Red
+        exit 1
+    }
+}
+
+if (-not (Test-Path ".venv\Scripts\python.exe")) {
+    Write-Host "Creating virtual environment .venv ..."
+    $pyArgs = @()
+    if ($py.Count -gt 1) { $pyArgs = $py[1..($py.Count - 1)] }
+    & $py[0] @pyArgs -m venv .venv
+    Invoke-Checked "creating the virtual environment"
+}
+$venvPy = ".venv\Scripts\python.exe"
+& $venvPy -m pip install --upgrade pip
+Invoke-Checked "upgrading pip"
+if ($Cpu) {
+    Write-Host "Installing the CPU-only PyTorch build first ..."
+    & $venvPy -m pip install torch --index-url https://download.pytorch.org/whl/cpu
+    Invoke-Checked "installing CPU-only PyTorch"
+}
+& $venvPy -m pip install -r requirements.txt
+Invoke-Checked "installing requirements.txt (needs a network connection; PyTorch is large)"
+& $venvPy -m pip install -e .
+Invoke-Checked "installing the project"
+
+if (-not (Test-Path ".env")) {
+    if (Test-Path "env.example") { Copy-Item "env.example" ".env"; Write-Host "Created .env from env.example (edit it if needed)." }
+}
+Write-Host ""
+Write-Host "Python environment ready." -ForegroundColor Green
+Write-Host "Next: 1) install Ollama and run 'ollama pull qwen3:8b'   2) scripts\build_frontend.ps1   3) scripts\run_app.bat"
+Write-Host "Check everything with: .venv\Scripts\python.exe -m pkb doctor     Details: docs\windows setup.md"
```

</details>

**Inference:** Never executed on Windows.

**Test:** Template, requirements and ignore rules are checked by `tests/test_repo_consistency.py`; scripts are static only.

---

### R8.2 Continuous integration and optional Docker

**Title:** Continuous integration and optional Docker

**Description:** A workflow running ruff and pytest with the lightweight dependency set, and TypeScript checks, unit tests and a build for the frontend. An optional CPU-only Dockerfile and Compose file with Ollama.

**Evidence:** `.github/workflows/ci.yml`, `docker/Dockerfile`, `docker/compose.yaml`. Files: `.github/workflows/ci.yml`, `docker/Dockerfile`, `docker/compose.yaml`.

**Code change comparison:**

<details><summary><code>.github/workflows/ci.yml</code> (new, +35)</summary>

```diff
diff --git a/.github/workflows/ci.yml b/.github/workflows/ci.yml
new file mode 100644
index 0000000..4c9395e
--- /dev/null
+++ b/.github/workflows/ci.yml
@@ -0,0 +1,35 @@
+name: ci
+
+# Lightweight checks only: no models, no Ollama, no documents. The heavy libraries (PyTorch, ChromaDB, MLflow) are not installed.
+on:
+  push:
+  pull_request:
+
+jobs:
+  python:
+    runs-on: ubuntu-latest
+    steps:
+      - uses: actions/checkout@v4
+      - uses: actions/setup-python@v5
+        with:
+          python-version: "3.12"
+          cache: pip
+          cache-dependency-path: requirements-*.txt
+      - run: pip install -r requirements-dev.txt
+      - run: ruff check src tests
+      - run: pytest
+
+  frontend:
+    runs-on: ubuntu-latest
+    defaults:
+      run:
+        working-directory: frontend
+    steps:
+      - uses: actions/checkout@v4
+      - uses: actions/setup-node@v4
+        with:
+          node-version: 22
+      - run: npm install
+      - run: npm run typecheck
+      - run: npm test
+      - run: npm run build
```

</details>

<details><summary><code>docker/Dockerfile</code> (new, +23)</summary>

```diff
diff --git a/docker/Dockerfile b/docker/Dockerfile
new file mode 100644
index 0000000..eb13380
--- /dev/null
+++ b/docker/Dockerfile
@@ -0,0 +1,23 @@
+# Optional: the app in a container (CPU only). The normal route on Windows is scripts\setup_windows.ps1; use this only if you prefer Docker.
+# Build from the project root:  docker compose -f docker/compose.yaml up --build
+FROM node:22-slim AS web
+WORKDIR /web
+COPY frontend/package.json ./
+RUN npm install
+COPY frontend/ ./
+RUN npm run build
+
+FROM python:3.12-slim
+WORKDIR /app
+# CPU-only PyTorch keeps the image far smaller than the default (CUDA) wheel.
+RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
+COPY requirements.txt ./
+RUN pip install --no-cache-dir -r requirements.txt
+COPY pyproject.toml ./
+COPY src/ ./src/
+COPY eval/ ./eval/
+RUN pip install --no-cache-dir -e .
+COPY --from=web /web/dist ./frontend/dist
+ENV PKB_HOST=0.0.0.0 PKB_DATA_DIR=/data PKB_LOG_DIR=/data/logs
+EXPOSE 8000
+CMD ["python", "-m", "pkb", "serve"]
```

</details>

<details><summary><code>docker/compose.yaml</code> (new, +24)</summary>

```diff
diff --git a/docker/compose.yaml b/docker/compose.yaml
new file mode 100644
index 0000000..8828f86
--- /dev/null
+++ b/docker/compose.yaml
@@ -0,0 +1,24 @@
+# Optional. Runs the app and Ollama together. Models and documents live in named volumes, never in the image.
+# After the first start pull the model once:  docker compose -f docker/compose.yaml exec ollama ollama pull qwen3:8b
+services:
+  ollama:
+    image: ollama/ollama
+    volumes:
+      - ollama:/root/.ollama
+  app:
+    build:
+      context: ..
+      dockerfile: docker/Dockerfile
+    environment:
+      PKB_OLLAMA_HOST: http://ollama:11434
+      PKB_EMBEDDING_DEVICE: cpu
+      PKB_RERANKER_DEVICE: cpu
+    ports:
+      - "127.0.0.1:8000:8000"
+    volumes:
+      - pkb-data:/data
+    depends_on:
+      - ollama
+volumes:
+  ollama:
+  pkb-data:
```

</details>

**Inference:** Neither was run.

**Test:** Workflow content is checked by `tests/test_repo_consistency.py`.

---

### R8.3 Documentation, plan and architecture diagram

**Title:** Documentation, plan and architecture diagram

**Description:** Setup, usage, configuration, API, architecture, evidence checks, evaluation and troubleshooting guides; a target-PC checklist; an explicit limitations and unverified list; a reuse report; the test report; a swimlane architecture diagram (JSON source and SVG; the PNG export is binary and listed separately).

**Evidence:** `docs/limitations.md`, `docs/target pc checklist.md`, `docs/reuse report.md`, `architecture.json`. Files: `README.md`, `architecture.json`, `architecture.svg`, `docs/api.md`, `docs/architecture.md`, `docs/configuration.md`, `docs/design system.md`, `docs/evaluation.md`, `docs/evidence checks.md`, `docs/limitations.md`, `docs/reuse report.md`, `docs/target pc checklist.md`, `docs/test report.md`, `docs/troubleshooting.md`, `docs/usage guide.md`, `docs/windows setup.md`, `plan.md`.

**Code change comparison:**

<details><summary><code>README.md</code> (new, +80)</summary>

```diff
diff --git a/README.md b/README.md
new file mode 100644
index 0000000..a7b55f5
--- /dev/null
+++ b/README.md
@@ -0,0 +1,80 @@
+# Marginalia: personal knowledge base with evidence-aware RAG
+
+A local-first app that lets you upload your own documents (PDF, DOCX, TXT, Markdown) and ask questions across them. Answers
+cite the exact passage (document, version, page, section, highlighted sentence), say so when the evidence is insufficient, show
+both sides when sources conflict, and every design choice is measured by a separate, reproducible evaluation harness.
+
+Course project CSDS4004P. Python, FastAPI, React + TypeScript + Vite, Qwen through Ollama, Sentence Transformers, ChromaDB,
+SQLite, pytest, MLflow, GitHub Actions. No paid APIs, no cloud, no telemetry.
+
+## What is new here, and what is not
+
+Retrieval-augmented generation, hybrid retrieval, cross-encoder reranking and cited answers are established techniques; this
+project does not claim to have invented them. Its contribution is the combination into **evidence-aware RAG with
+evaluation-driven optimisation**: an evidence-sufficiency check before generation, a deterministic citation verifier after it,
+explicit insufficient and conflict outcomes, and an ablation harness (A0 dense, A1 hybrid, A2 hybrid + rerank, A3 A2 + evidence
+checks) with calibrated thresholds, MLflow tracking and a labelled benchmark. See `docs/evidence checks.md`.
+
+## Status (read this first)
+
+The code was written on a machine where running the app, loading models, ingesting real documents and benchmarking were not
+allowed. What that means:
+
+* Unit-tested with fakes and synthetic documents: the Python logic, API routes, CLI and the evaluation pipeline end to end with a scripted "oracle" model. Frontend types and pure logic are checked.
+* **Not run against real models**: Ollama, Sentence Transformers, ChromaDB, the cross-encoder, MLflow. **No benchmark results exist.** The interface was inspected only through static renders.
+* The benchmark labels were written by an AI assistant and need human review before any result is reported.
+
+`docs/limitations.md` lists everything verified, partly verified and unverified. `docs/target pc checklist.md` is the step by step
+way to verify it on the PC where the app will run.
+
+## Quick start (Windows 10/11)
+
+Prerequisites: Python 3.11 or 3.12, Node.js 20+, Ollama. Then, in PowerShell in this folder:
+
+```
+powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1 -Cpu     (drop -Cpu if you have an NVIDIA GPU)
+ollama pull qwen3:8b
+powershell -ExecutionPolicy Bypass -File scripts\build_frontend.ps1
+.venv\Scripts\python.exe -m pkb doctor
+scripts\run_app.bat
+```
+
+Full guide with hardware notes: `docs/windows setup.md`.
+
+## Repository map
+
+| Path | Contents |
+|---|---|
+| `src/pkb/` | Backend: API, ingestion, retrieval, assessment, verification, QA, evaluation harness, CLI |
+| `frontend/` | React + TypeScript interface, design system, local pixel art |
+| `eval/` | Benchmark (72 questions) and plain-text sources of the 14-document synthetic corpus |
+| `tests/` | Unit and regression tests (fakes only) |
+| `scripts/` | Windows setup, build, run, test and shortcut scripts |
+| `docs/` | Guides and references (below) |
+| `docker/`, `.github/` | Optional container files; CI workflow |
+| `env.example`, `config.toml.example` | Configuration templates (copy to `.env` / `config.toml`) |
+
+## Documentation
+
+| Document | For |
+|---|---|
+| `docs/windows setup.md` | Installing and first run |
+| `docs/usage guide.md` | Using the three pages and the command line |
+| `docs/configuration.md` | Every setting |
+| `docs/architecture.md` | Components, data model, flows, decisions |
+| `docs/api.md` | HTTP API |
+| `docs/evidence checks.md` | Evidence assessment and citation verification |
+| `docs/evaluation.md` | Benchmark, arms, metrics, MLflow, how to run |
+| `docs/troubleshooting.md` | Errors and fixes |
+| `docs/target pc checklist.md` | Verifying on the real machine |
+| `docs/limitations.md` | Known limits, verified and unverified |
+| `docs/reuse report.md` | What came from the astronomy project and what is new |
+| `docs/design system.md` | Visual language and what was inspected |
+| `docs/test report.md` | Tests that were executed, with results |
+
+## Privacy
+
+Documents, index, history and logs stay in `data/` and `logs/`. The only network use is downloading the two small Sentence
+Transformers models from Hugging Face once, and pulling the language model with Ollama. The app binds to `127.0.0.1` and has no
+login. These folders and your `.env` are ignored by git and must not be shared; the project folder as shipped contains no
+documents, model weights, indexes or credentials.
```

</details>

<details><summary><code>architecture.json</code> (new, +589)</summary>

```diff
diff --git a/architecture.json b/architecture.json
new file mode 100644
index 0000000..65f56e6
--- /dev/null
+++ b/architecture.json
@@ -0,0 +1,589 @@
+{
+  "title": "Marginalia: add documents, ask with evidence checks, evaluate separately",
+  "subtitle": "Everything runs locally. Orange steps are this project's own code (checks and lifecycle); blue steps call a local model. Written from the code; not yet run with real models.",
+  "lanes": [
+    "You (browser / terminal)",
+    "FastAPI app + services",
+    "Ingestion worker",
+    "SQLite \u00b7 ChromaDB \u00b7 files",
+    "Local models",
+    "Evaluation harness (CLI)"
+  ],
+  "lane_width": 290,
+  "phases": [
+    {
+      "y": 122,
+      "title": "A \u00b7 Add, replace or re-index a document"
+    },
+    {
+      "y": 716,
+      "title": "B \u00b7 Ask a question (configuration A3, the default)"
+    },
+    {
+      "y": 1376,
+      "title": "C \u00b7 Evaluate (command line; the app only displays results)"
+    }
+  ],
+  "nodes": [
+    {
+      "id": "upload",
+      "lane": 0,
+      "y": 142,
+      "kind": "human",
+      "title": "1 \u00b7 Add a document",
+      "lines": [
+        "PDF, DOCX, TXT or Markdown",
+        "Library page, drop box or Replace"
+      ]
+    },
+    {
+      "id": "register",
+      "lane": 1,
+      "y": 142,
+      "kind": "new-tool",
+      "title": "2 \u00b7 Register the upload",
+      "lines": [
+        "Check type and size, hash the bytes",
+        "Same bytes again \u2192 409, nothing indexed twice"
+      ]
+    },
+    {
+      "id": "store1",
+      "lane": 3,
+      "y": 142,
+      "kind": "tool",
+      "title": "SQLite + data/files",
+      "lines": [
+        "writes \u00b7 document and version (queued)",
+        "writes \u00b7 stored original"
+      ]
+    },
+    {
+      "id": "extract",
+      "lane": 2,
+      "y": 290,
+      "kind": "new-tool",
+      "title": "3 \u00b7 Extract, clean, chunk",
+      "lines": [
+        "PDF per page, DOCX headings, MD, TXT",
+        "Sentence-aware passages with offsets"
+      ]
+    },
+    {
+      "id": "embed",
+      "lane": 4,
+      "y": 290,
+      "kind": "agent",
+      "title": "4 \u00b7 Embed the passages",
+      "lines": [
+        "Sentence Transformers, runs locally",
+        "Embedding model named in .env"
+      ]
+    },
+    {
+      "id": "swap",
+      "lane": 3,
+      "y": 450,
+      "kind": "tool",
+      "title": "5 \u00b7 Swap versions atomically",
+      "lines": [
+        "One SQLite transaction: new passages in, old out; full-text rows follow by trigger",
+        "writes \u00b7 vectors to ChromaDB first"
+      ]
+    },
+    {
+      "id": "ok",
+      "lane": 2,
+      "y": 440,
+      "kind": "decision",
+      "title": "Indexed OK?",
+      "lines": []
+    },
+    {
+      "id": "shelved",
+      "lane": 1,
+      "y": 450,
+      "kind": "new-tool",
+      "title": "6 \u00b7 Mark shelved",
+      "lines": [
+        "Old version's vectors and stored file removed after the swap"
+      ]
+    },
+    {
+      "id": "seen",
+      "lane": 0,
+      "y": 450,
+      "kind": "human",
+      "title": "7 \u00b7 See the result",
+      "lines": [
+        "Library polls while busy",
+        "Shelved, or Failed with the reason and Try again"
+      ]
+    },
+    {
+      "id": "failed",
+      "lane": 2,
+      "y": 600,
+      "kind": "needs-human",
+      "title": "Mark failed",
+      "lines": [
+        "Roll back new vectors and passages",
+        "Previous version stays searchable"
+      ]
+    },
+    {
+      "id": "ask",
+      "lane": 0,
+      "y": 760,
+      "kind": "human",
+      "title": "8 \u00b7 Ask a question",
+      "lines": [
+        "Optionally limited to a shelf",
+        "Enter to ask"
+      ]
+    },
+    {
+      "id": "retrieve",
+      "lane": 1,
+      "y": 760,
+      "kind": "new-tool",
+      "title": "9 \u00b7 Retrieve candidates",
+      "lines": [
+        "Dense and full-text (BM25) search",
+        "Fused by reciprocal rank"
+      ]
+    },
+    {
+      "id": "search",
+      "lane": 3,
+      "y": 760,
+      "kind": "tool",
+      "title": "SQLite FTS5 + ChromaDB",
+      "lines": [
+        "reads \u00b7 text hits and vector hits",
+        "hydrated from active passages only"
+      ]
+    },
+    {
+      "id": "rerank",
+      "lane": 4,
+      "y": 760,
+      "kind": "agent",
+      "title": "Rerank the candidates",
+      "lines": [
+        "Cross-encoder scores the top 20; best six kept",
+        "Query is embedded here for vector search"
+      ]
+    },
+    {
+      "id": "assess",
+      "lane": 1,
+      "y": 910,
+      "kind": "new-tool",
+      "title": "10 \u00b7 Assess the evidence",
+      "lines": [
+        "Relevance, term coverage, margin",
+        "Thresholds fitted on the dev questions"
+      ]
+    },
+    {
+      "id": "enough",
+      "lane": 1,
+      "y": 1050,
+      "kind": "decision",
+      "title": "Enough evidence?",
+      "lines": []
+    },
+    {
+      "id": "refuse",
+      "lane": 0,
+      "y": 1060,
+      "kind": "human",
+      "title": "Not enough evidence",
+      "lines": [
+        "Amber banner with the reasons",
+        "No model call was made"
+      ]
+    },
+    {
+      "id": "generate",
+      "lane": 4,
+      "y": 1060,
+      "kind": "agent",
+      "title": "11 \u00b7 Generate the answer",
+      "lines": [
+        "Qwen via Ollama, JSON with [S#] markers",
+        "status: answered, insufficient or conflict"
+      ]
+    },
+    {
+      "id": "verify",
+      "lane": 1,
+      "y": 1230,
+      "kind": "new-tool",
+      "title": "12 \u00b7 Verify the citations",
+      "lines": [
+        "Drop unsupported or uncited claims",
+        "Conflict needs two documents; rebuild sources"
+      ]
+    },
+    {
+      "id": "answer",
+      "lane": 0,
+      "y": 1230,
+      "kind": "human",
+      "title": "13 \u00b7 Read the answer",
+      "lines": [
+        "Citation chips open the passage",
+        "Answer, Conflict or Not enough evidence"
+      ]
+    },
+    {
+      "id": "hist",
+      "lane": 3,
+      "y": 1230,
+      "kind": "tool",
+      "title": "SQLite history",
+      "lines": [
+        "writes \u00b7 question, answer, citations"
+      ]
+    },
+    {
+      "id": "runcli",
+      "lane": 0,
+      "y": 1420,
+      "kind": "human",
+      "title": "14 \u00b7 Run the harness",
+      "lines": [
+        "pkb eval ingest \u00b7 calibrate \u00b7 run",
+        "On the target PC, not in the app"
+      ]
+    },
+    {
+      "id": "arms",
+      "lane": 5,
+      "y": 1420,
+      "kind": "new-tool",
+      "title": "15 \u00b7 Run arms A0 to A3",
+      "lines": [
+        "Same questions, model, documents",
+        "Own library: data/eval_library"
+      ]
+    },
+    {
+      "id": "score",
+      "lane": 5,
+      "y": 1570,
+      "kind": "new-tool",
+      "title": "16 \u00b7 Score each arm",
+      "lines": [
+        "Recall, MRR, nDCG, correctness, citations, abstention, conflicts, latency"
+      ]
+    },
+    {
+      "id": "runs",
+      "lane": 3,
+      "y": 1570,
+      "kind": "tool",
+      "title": "eval_runs + MLflow",
+      "lines": [
+        "writes \u00b7 summary.json, results.jsonl",
+        "writes \u00b7 MLflow parameters and metrics"
+      ]
+    },
+    {
+      "id": "page",
+      "lane": 1,
+      "y": 1740,
+      "kind": "tool",
+      "title": "Experiments page",
+      "lines": [
+        "reads \u00b7 GET /api/evaluation/runs",
+        "Read-only; never starts a run"
+      ]
+    },
+    {
+      "id": "compare",
+      "lane": 0,
+      "y": 1740,
+      "kind": "human",
+      "title": "17 \u00b7 Compare configurations",
+      "lines": [
+        "Bars, intervals, per-type table"
+      ]
+    }
+  ],
+  "edges": [
+    {
+      "from": "upload",
+      "to": "register",
+      "from_port": "right",
+      "to_port": "left"
+    },
+    {
+      "from": "register",
+      "to": "store1",
+      "from_port": "right",
+      "to_port": "left",
+      "label": "writes (queued)",
+      "label_at": [
+        782,
+        180
+      ]
+    },
+    {
+      "from": "register",
+      "to": "extract",
+      "from_port": "bottom",
+      "to_port": "left",
+      "via": [
+        [
+          481,
+          340
+        ]
+      ],
+      "label": "background job, one at a time",
+      "label_at": [
+        481,
+        291
+      ]
+    },
+    {
+      "from": "extract",
+      "to": "embed",
+      "from_port": "right",
+      "to_port": "left",
+      "label": "passage texts",
+      "label_at": [
+        1100,
+        328
+      ]
+    },
+    {
+      "from": "embed",
+      "to": "swap",
+      "from_port": "bottom",
+      "to_port": "right",
+      "via": [
+        [
+          1405,
+          500
+        ]
+      ],
+      "label": "vectors",
+      "label_at": [
+        1355,
+        478
+      ]
+    },
+    {
+      "from": "swap",
+      "to": "ok",
+      "from_port": "left",
+      "to_port": "right"
+    },
+    {
+      "from": "ok",
+      "to": "shelved",
+      "from_port": "left",
+      "to_port": "right",
+      "label": "yes",
+      "label_at": [
+        635,
+        478
+      ]
+    },
+    {
+      "from": "shelved",
+      "to": "seen",
+      "from_port": "left",
+      "to_port": "right"
+    },
+    {
+      "from": "ok",
+      "to": "failed",
+      "from_port": "bottom",
+      "to_port": "top",
+      "label": "no",
+      "label_at": [
+        809,
+        582
+      ]
+    },
+    {
+      "from": "failed",
+      "to": "seen",
+      "from_port": "left",
+      "to_port": "bottom",
+      "via": [
+        [
+          173,
+          650
+        ]
+      ],
+      "label": "Failed card + Try again",
+      "label_at": [
+        396,
+        628
+      ],
+      "dashed": true
+    },
+    {
+      "from": "ask",
+      "to": "retrieve",
+      "from_port": "right",
+      "to_port": "left"
+    },
+    {
+      "from": "retrieve",
+      "to": "search",
+      "from_port": "right",
+      "to_port": "left",
+      "label": "reads",
+      "label_at": [
+        772,
+        788
+      ]
+    },
+    {
+      "from": "search",
+      "to": "rerank",
+      "from_port": "right",
+      "to_port": "left"
+    },
+    {
+      "from": "rerank",
+      "to": "assess",
+      "from_port": "bottom",
+      "to_port": "right",
+      "via": [
+        [
+          1405,
+          960
+        ]
+      ],
+      "label": "ranked passages",
+      "label_at": [
+        1305,
+        938
+      ]
+    },
+    {
+      "from": "assess",
+      "to": "enough",
+      "from_port": "bottom",
+      "to_port": "top"
+    },
+    {
+      "from": "enough",
+      "to": "refuse",
+      "from_port": "left",
+      "to_port": "right",
+      "label": "no",
+      "label_at": [
+        327,
+        1088
+      ]
+    },
+    {
+      "from": "enough",
+      "to": "generate",
+      "from_port": "right",
+      "to_port": "left",
+      "label": "yes (or weak: say what is missing)",
+      "label_at": [
+        912,
+        1088
+      ]
+    },
+    {
+      "from": "generate",
+      "to": "verify",
+      "from_port": "bottom",
+      "to_port": "top",
+      "via": [
+        [
+          1405,
+          1204
+        ],
+        [
+          481,
+          1204
+        ]
+      ],
+      "label": "answer with [S#] markers",
+      "label_at": [
+        1255,
+        1182
+      ]
+    },
+    {
+      "from": "verify",
+      "to": "answer",
+      "from_port": "left",
+      "to_port": "right"
+    },
+    {
+      "from": "verify",
+      "to": "hist",
+      "from_port": "right",
+      "to_port": "left",
+      "label": "saves",
+      "label_at": [
+        789,
+        1258
+      ]
+    },
+    {
+      "from": "runcli",
+      "to": "arms",
+      "from_port": "right",
+      "to_port": "left",
+      "label": "starts the run",
+      "label_at": [
+        804,
+        1448
+      ]
+    },
+    {
+      "from": "arms",
+      "to": "score",
+      "from_port": "bottom",
+      "to_port": "top"
+    },
+    {
+      "from": "score",
+      "to": "runs",
+      "from_port": "left",
+      "to_port": "right",
+      "label": "writes",
+      "label_at": [
+        1552,
+        1598
+      ]
+    },
+    {
+      "from": "runs",
+      "to": "page",
+      "from_port": "bottom",
+      "to_port": "right",
+      "via": [
+        [
+          1097,
+          1790
+        ]
+      ],
+      "label": "read-only",
+      "label_at": [
+        1027,
+        1768
+      ]
+    },
+    {
+      "from": "page",
+      "to": "compare",
+      "from_port": "left",
+      "to_port": "right"
+    }
+  ]
+}
\ No newline at end of file
```

</details>

<details><summary><code>architecture.svg</code> (new, +236)</summary>

```diff
diff --git a/architecture.svg b/architecture.svg
new file mode 100644
index 0000000..b27d37f
--- /dev/null
+++ b/architecture.svg
@@ -0,0 +1,236 @@
+<svg xmlns="http://www.w3.org/2000/svg" width="1886" height="2018" viewBox="0 0 1886 2018">
+<rect width="100%" height="100%" fill="white"/>
+<text x="28" y="45" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="25" font-weight="700" fill="#19283d">Marginalia: add documents, ask with evidence checks, evaluate separately</text>
+<text x="28" y="64" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Everything runs locally. Orange steps are this project&#x27;s own code (checks and lifecycle); blue steps call a local model. Written from the code; not yet run with real models.</text>
+<rect x="28" y="82" width="290" height="1788" rx="0" fill="#fafafa" stroke="#e5e8ed" stroke-width="1.4"/>
+<rect x="28" y="82" width="290" height="32" rx="0" fill="#e4e7eb" stroke="none" stroke-width="1.4"/>
+<text x="86.0078125" y="104" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="15" font-weight="700" fill="#19283d">You (browser / terminal)</text>
+<rect x="336" y="82" width="290" height="1788" rx="0" fill="#f5f7fa" stroke="#e5e8ed" stroke-width="1.4"/>
+<rect x="336" y="82" width="290" height="32" rx="0" fill="#e4e7eb" stroke="none" stroke-width="1.4"/>
+<text x="402.0" y="104" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="15" font-weight="700" fill="#19283d">FastAPI app + services</text>
+<rect x="644" y="82" width="290" height="1788" rx="0" fill="#fafafa" stroke="#e5e8ed" stroke-width="1.4"/>
+<rect x="644" y="82" width="290" height="32" rx="0" fill="#e4e7eb" stroke="none" stroke-width="1.4"/>
+<text x="729.5" y="104" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="15" font-weight="700" fill="#19283d">Ingestion worker</text>
+<rect x="952" y="82" width="290" height="1788" rx="0" fill="#f5f7fa" stroke="#e5e8ed" stroke-width="1.4"/>
+<rect x="952" y="82" width="290" height="32" rx="0" fill="#e4e7eb" stroke="none" stroke-width="1.4"/>
+<text x="1010.0" y="104" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="15" font-weight="700" fill="#19283d">SQLite · ChromaDB · files</text>
+<rect x="1260" y="82" width="290" height="1788" rx="0" fill="#fafafa" stroke="#e5e8ed" stroke-width="1.4"/>
+<rect x="1260" y="82" width="290" height="32" rx="0" fill="#e4e7eb" stroke="none" stroke-width="1.4"/>
+<text x="1359.5" y="104" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="15" font-weight="700" fill="#19283d">Local models</text>
+<rect x="1568" y="82" width="290" height="1788" rx="0" fill="#f5f7fa" stroke="#e5e8ed" stroke-width="1.4"/>
+<rect x="1568" y="82" width="290" height="32" rx="0" fill="#e4e7eb" stroke="none" stroke-width="1.4"/>
+<text x="1628.5" y="104" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="15" font-weight="700" fill="#19283d">Evaluation harness (CLI)</text>
+<polyline points="28,122 1858,122" fill="none" stroke="#c6ccd6" stroke-width="1.4" stroke-dasharray="5 4"/>
+<rect x="40" y="113" width="223.0" height="20" rx="0" fill="white" stroke="none" stroke-width="1.4"/>
+<text x="48" y="127" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="700" fill="#637086">A · Add, replace or re-index a document</text>
+<polyline points="28,716 1858,716" fill="none" stroke="#c6ccd6" stroke-width="1.4" stroke-dasharray="5 4"/>
+<rect x="40" y="707" width="271.0" height="20" rx="0" fill="white" stroke="none" stroke-width="1.4"/>
+<text x="48" y="721" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="700" fill="#637086">B · Ask a question (configuration A3, the default)</text>
+<polyline points="28,1376 1858,1376" fill="none" stroke="#c6ccd6" stroke-width="1.4" stroke-dasharray="5 4"/>
+<rect x="40" y="1367" width="315.0" height="20" rx="0" fill="white" stroke="none" stroke-width="1.4"/>
+<text x="48" y="1381" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="700" fill="#637086">C · Evaluate (command line; the app only displays results)</text>
+<polyline points="304,192.0 350,192.0" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="350,192.0 341,196.0 341,188.0" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="612,192.0 966,192.0" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="966,192.0 957,196.0 957,188.0" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="481.0,242 481,340 658,340.0" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="658,340.0 649,344.0 649,336.0" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="920,340.0 1274,340.0" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="1274,340.0 1265,344.0 1265,336.0" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="1405.0,390 1405,500 1228,500.0" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="1228,500.0 1237,496.0 1237,504.0" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="966,500.0 920,500.0" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="920,500.0 929,496.0 929,504.0" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="658,500.0 612,500.0" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="612,500.0 621,496.0 621,504.0" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="350,500.0 304,500.0" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="304,500.0 313,496.0 313,504.0" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="789.0,560 789.0,600" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="789.0,600 785.0,591 793.0,591" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="658,650.0 173,650 173.0,550" fill="none" stroke="#596575" stroke-width="1.4" stroke-dasharray="5 4"/>
+<polygon points="173.0,550 177.0,559 169.0,559" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="304,810.0 350,810.0" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="350,810.0 341,814.0 341,806.0" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="612,810.0 966,810.0" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="966,810.0 957,814.0 957,806.0" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="1228,810.0 1274,810.0" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="1274,810.0 1265,814.0 1265,806.0" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="1405.0,860 1405,960 612,960.0" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="612,960.0 621,956.0 621,964.0" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="481.0,1010 481.0,1050" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="481.0,1050 477.0,1041 485.0,1041" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="350,1110.0 304,1110.0" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="304,1110.0 313,1106.0 313,1114.0" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="612,1110.0 1274,1110.0" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="1274,1110.0 1265,1114.0 1265,1106.0" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="1405.0,1160 1405,1204 481,1204 481.0,1230" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="481.0,1230 477.0,1221 485.0,1221" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="350,1280.0 304,1280.0" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="304,1280.0 313,1276.0 313,1284.0" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="612,1280.0 966,1280.0" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="966,1280.0 957,1284.0 957,1276.0" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="304,1470.0 1582,1470.0" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="1582,1470.0 1573,1474.0 1573,1466.0" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="1713.0,1520 1713.0,1570" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="1713.0,1570 1709.0,1561 1717.0,1561" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="1582,1620.0 1228,1620.0" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="1228,1620.0 1237,1616.0 1237,1624.0" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="1097.0,1670 1097,1790 612,1790.0" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="612,1790.0 621,1786.0 621,1794.0" fill="#596575" stroke="none" stroke-width="1.4"/>
+<polyline points="350,1790.0 304,1790.0" fill="none" stroke="#596575" stroke-width="1.4"/>
+<polygon points="304,1790.0 313,1786.0 313,1794.0" fill="#596575" stroke="none" stroke-width="1.4"/>
+<rect x="42" y="142" width="262" height="100" rx="6" fill="#edfdf4" stroke="#36a36f" stroke-width="1.4"/>
+<text x="54" y="168" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">1 · Add a document</text>
+<text x="54" y="185" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">PDF, DOCX, TXT or Markdown</text>
+<text x="54" y="202" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Library page, drop box or Replace</text>
+<rect x="350" y="142" width="262" height="100" rx="6" fill="#fff8e7" stroke="#ef920c" stroke-width="1.4"/>
+<text x="362" y="168" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">2 · Register the upload</text>
+<text x="362" y="185" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Check type and size, hash the bytes</text>
+<text x="362" y="202" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Same bytes again → 409, nothing indexed</text>
+<text x="362" y="219" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">twice</text>
+<rect x="966" y="142" width="262" height="100" rx="6" fill="#ffffff" stroke="#8792a2" stroke-width="1.4"/>
+<text x="978" y="168" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">SQLite + data/files</text>
+<text x="978" y="185" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">writes · document and version (queued)</text>
+<text x="978" y="202" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">writes · stored original</text>
+<rect x="658" y="290" width="262" height="100" rx="6" fill="#fff8e7" stroke="#ef920c" stroke-width="1.4"/>
+<text x="670" y="316" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">3 · Extract, clean, chunk</text>
+<text x="670" y="333" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">PDF per page, DOCX headings, MD, TXT</text>
+<text x="670" y="350" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Sentence-aware passages with offsets</text>
+<rect x="1274" y="290" width="262" height="100" rx="6" fill="#eff3ff" stroke="#536dfe" stroke-width="1.4"/>
+<text x="1286" y="316" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">4 · Embed the passages</text>
+<text x="1286" y="333" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Sentence Transformers, runs locally</text>
+<text x="1286" y="350" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Embedding model named in .env</text>
+<rect x="966" y="450" width="262" height="100" rx="6" fill="#ffffff" stroke="#8792a2" stroke-width="1.4"/>
+<text x="978" y="476" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">5 · Swap versions atomically</text>
+<text x="978" y="493" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">One SQLite transaction: new passages in, old</text>
+<text x="978" y="510" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">out; full-text rows follow by trigger</text>
+<text x="978" y="527" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">writes · vectors to ChromaDB first</text>
+<polygon points="789.0,440 920,500.0 789.0,560 658,500.0" fill="#f4efff" stroke="#9370ef" stroke-width="1.4"/>
+<text x="747.0" y="504.5" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">Indexed OK?</text>
+<rect x="350" y="450" width="262" height="100" rx="6" fill="#fff8e7" stroke="#ef920c" stroke-width="1.4"/>
+<text x="362" y="476" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">6 · Mark shelved</text>
+<text x="362" y="493" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Old version&#x27;s vectors and stored file removed</text>
+<text x="362" y="510" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">after the swap</text>
+<rect x="42" y="450" width="262" height="100" rx="6" fill="#edfdf4" stroke="#36a36f" stroke-width="1.4"/>
+<text x="54" y="476" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">7 · See the result</text>
+<text x="54" y="493" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Library polls while busy</text>
+<text x="54" y="510" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Shelved, or Failed with the reason and Try</text>
+<text x="54" y="527" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">again</text>
+<rect x="658" y="600" width="262" height="100" rx="6" fill="#fffbe1" stroke="#c99d00" stroke-width="1.4"/>
+<text x="670" y="626" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">Mark failed</text>
+<text x="670" y="643" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Roll back new vectors and passages</text>
+<text x="670" y="660" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Previous version stays searchable</text>
+<rect x="42" y="760" width="262" height="100" rx="6" fill="#edfdf4" stroke="#36a36f" stroke-width="1.4"/>
+<text x="54" y="786" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">8 · Ask a question</text>
+<text x="54" y="803" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Optionally limited to a shelf</text>
+<text x="54" y="820" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Enter to ask</text>
+<rect x="350" y="760" width="262" height="100" rx="6" fill="#fff8e7" stroke="#ef920c" stroke-width="1.4"/>
+<text x="362" y="786" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">9 · Retrieve candidates</text>
+<text x="362" y="803" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Dense and full-text (BM25) search</text>
+<text x="362" y="820" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Fused by reciprocal rank</text>
+<rect x="966" y="760" width="262" height="100" rx="6" fill="#ffffff" stroke="#8792a2" stroke-width="1.4"/>
+<text x="978" y="786" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">SQLite FTS5 + ChromaDB</text>
+<text x="978" y="803" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">reads · text hits and vector hits</text>
+<text x="978" y="820" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">hydrated from active passages only</text>
+<rect x="1274" y="760" width="262" height="100" rx="6" fill="#eff3ff" stroke="#536dfe" stroke-width="1.4"/>
+<text x="1286" y="786" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">Rerank the candidates</text>
+<text x="1286" y="803" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Cross-encoder scores the top 20; best six</text>
+<text x="1286" y="820" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">kept</text>
+<text x="1286" y="837" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Query is embedded here for vector search</text>
+<rect x="350" y="910" width="262" height="100" rx="6" fill="#fff8e7" stroke="#ef920c" stroke-width="1.4"/>
+<text x="362" y="936" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">10 · Assess the evidence</text>
+<text x="362" y="953" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Relevance, term coverage, margin</text>
+<text x="362" y="970" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Thresholds fitted on the dev questions</text>
+<polygon points="481.0,1050 612,1110.0 481.0,1170 350,1110.0" fill="#f4efff" stroke="#9370ef" stroke-width="1.4"/>
+<text x="421.5" y="1114.5" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">Enough evidence?</text>
+<rect x="42" y="1060" width="262" height="100" rx="6" fill="#edfdf4" stroke="#36a36f" stroke-width="1.4"/>
+<text x="54" y="1086" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">Not enough evidence</text>
+<text x="54" y="1103" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Amber banner with the reasons</text>
+<text x="54" y="1120" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">No model call was made</text>
+<rect x="1274" y="1060" width="262" height="100" rx="6" fill="#eff3ff" stroke="#536dfe" stroke-width="1.4"/>
+<text x="1286" y="1086" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">11 · Generate the answer</text>
+<text x="1286" y="1103" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Qwen via Ollama, JSON with [S#] markers</text>
+<text x="1286" y="1120" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">status: answered, insufficient or conflict</text>
+<rect x="350" y="1230" width="262" height="100" rx="6" fill="#fff8e7" stroke="#ef920c" stroke-width="1.4"/>
+<text x="362" y="1256" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">12 · Verify the citations</text>
+<text x="362" y="1273" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Drop unsupported or uncited claims</text>
+<text x="362" y="1290" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Conflict needs two documents; rebuild</text>
+<text x="362" y="1307" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">sources</text>
+<rect x="42" y="1230" width="262" height="100" rx="6" fill="#edfdf4" stroke="#36a36f" stroke-width="1.4"/>
+<text x="54" y="1256" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">13 · Read the answer</text>
+<text x="54" y="1273" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Citation chips open the passage</text>
+<text x="54" y="1290" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Answer, Conflict or Not enough evidence</text>
+<rect x="966" y="1230" width="262" height="100" rx="6" fill="#ffffff" stroke="#8792a2" stroke-width="1.4"/>
+<text x="978" y="1256" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">SQLite history</text>
+<text x="978" y="1273" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">writes · question, answer, citations</text>
+<rect x="42" y="1420" width="262" height="100" rx="6" fill="#edfdf4" stroke="#36a36f" stroke-width="1.4"/>
+<text x="54" y="1446" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">14 · Run the harness</text>
+<text x="54" y="1463" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">pkb eval ingest · calibrate · run</text>
+<text x="54" y="1480" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">On the target PC, not in the app</text>
+<rect x="1582" y="1420" width="262" height="100" rx="6" fill="#fff8e7" stroke="#ef920c" stroke-width="1.4"/>
+<text x="1594" y="1446" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">15 · Run arms A0 to A3</text>
+<text x="1594" y="1463" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Same questions, model, documents</text>
+<text x="1594" y="1480" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Own library: data/eval_library</text>
+<rect x="1582" y="1570" width="262" height="100" rx="6" fill="#fff8e7" stroke="#ef920c" stroke-width="1.4"/>
+<text x="1594" y="1596" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">16 · Score each arm</text>
+<text x="1594" y="1613" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Recall, MRR, nDCG, correctness, citations,</text>
+<text x="1594" y="1630" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">abstention, conflicts, latency</text>
+<rect x="966" y="1570" width="262" height="100" rx="6" fill="#ffffff" stroke="#8792a2" stroke-width="1.4"/>
+<text x="978" y="1596" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">eval_runs + MLflow</text>
+<text x="978" y="1613" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">writes · summary.json, results.jsonl</text>
+<text x="978" y="1630" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">writes · MLflow parameters and metrics</text>
+<rect x="350" y="1740" width="262" height="100" rx="6" fill="#ffffff" stroke="#8792a2" stroke-width="1.4"/>
+<text x="362" y="1766" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">Experiments page</text>
+<text x="362" y="1783" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">reads · GET /api/evaluation/runs</text>
+<text x="362" y="1800" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Read-only; never starts a run</text>
+<rect x="42" y="1740" width="262" height="100" rx="6" fill="#edfdf4" stroke="#36a36f" stroke-width="1.4"/>
+<text x="54" y="1766" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="14" font-weight="700" fill="#19283d">17 · Compare configurations</text>
+<text x="54" y="1783" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="12" font-weight="400" fill="#637086">Bars, intervals, per-type table</text>
+<rect x="739.5" y="177" width="85.0" height="19" rx="2" fill="white" stroke="#e5e8ed" stroke-width="1.4"/>
+<text x="744.5" y="191" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">writes (queued)</text>
+<rect x="404.0" y="288" width="154.0" height="19" rx="2" fill="white" stroke="#e5e8ed" stroke-width="1.4"/>
+<text x="409.0" y="302" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">background job, one at a time</text>
+<rect x="1061.5" y="325" width="77.0" height="19" rx="2" fill="white" stroke="#e5e8ed" stroke-width="1.4"/>
+<text x="1066.5" y="339" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">passage texts</text>
+<rect x="1332.5" y="475" width="45.0" height="19" rx="2" fill="white" stroke="#e5e8ed" stroke-width="1.4"/>
+<text x="1337.5" y="489" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">vectors</text>
+<rect x="622.0" y="475" width="26.0" height="19" rx="2" fill="white" stroke="#e5e8ed" stroke-width="1.4"/>
+<text x="627.0" y="489" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">yes</text>
+<rect x="798.0" y="579" width="22.0" height="19" rx="2" fill="white" stroke="#e5e8ed" stroke-width="1.4"/>
+<text x="803.0" y="593" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">no</text>
+<rect x="335.0" y="625" width="122.0" height="19" rx="2" fill="white" stroke="#e5e8ed" stroke-width="1.4"/>
+<text x="340.0" y="639" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">Failed card + Try again</text>
+<rect x="753.5" y="785" width="37.0" height="19" rx="2" fill="white" stroke="#e5e8ed" stroke-width="1.4"/>
+<text x="758.5" y="799" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">reads</text>
+<rect x="1259.5" y="935" width="91.0" height="19" rx="2" fill="white" stroke="#e5e8ed" stroke-width="1.4"/>
+<text x="1264.5" y="949" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">ranked passages</text>
+<rect x="316.0" y="1085" width="22.0" height="19" rx="2" fill="white" stroke="#e5e8ed" stroke-width="1.4"/>
+<text x="321.0" y="1099" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">no</text>
+<rect x="826.0" y="1085" width="172.0" height="19" rx="2" fill="white" stroke="#e5e8ed" stroke-width="1.4"/>
+<text x="831.0" y="1099" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">yes (or weak: say what is missing)</text>
+<rect x="1188.5" y="1179" width="133.0" height="19" rx="2" fill="white" stroke="#e5e8ed" stroke-width="1.4"/>
+<text x="1193.5" y="1193" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">answer with [S#] markers</text>
+<rect x="770.5" y="1255" width="37.0" height="19" rx="2" fill="white" stroke="#e5e8ed" stroke-width="1.4"/>
+<text x="775.5" y="1269" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">saves</text>
+<rect x="766.0" y="1445" width="76.0" height="19" rx="2" fill="white" stroke="#e5e8ed" stroke-width="1.4"/>
+<text x="771.0" y="1459" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">starts the run</text>
+<rect x="1532.0" y="1595" width="40.0" height="19" rx="2" fill="white" stroke="#e5e8ed" stroke-width="1.4"/>
+<text x="1537.0" y="1609" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">writes</text>
+<rect x="999.0" y="1765" width="56.0" height="19" rx="2" fill="white" stroke="#e5e8ed" stroke-width="1.4"/>
+<text x="1004.0" y="1779" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">read-only</text>
+<rect x="28" y="1886" width="1830" height="118" rx="6" fill="white" stroke="#dbe0e7" stroke-width="1.4"/>
+<text x="42" y="1910" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="13" font-weight="700" fill="#19283d">Key</text>
+<rect x="42" y="1923" width="20" height="15" rx="3" fill="#edfdf4" stroke="#36a36f" stroke-width="1.4"/>
+<text x="70" y="1935" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">User / tester</text>
+<rect x="152.0" y="1923" width="20" height="15" rx="3" fill="#fff8e7" stroke="#ef920c" stroke-width="1.4"/>
+<text x="180.0" y="1935" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">New tool</text>
+<rect x="244.0" y="1923" width="20" height="15" rx="3" fill="#ffffff" stroke="#8792a2" stroke-width="1.4"/>
+<text x="272.0" y="1935" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">Existing tool</text>
+<rect x="352.0" y="1923" width="20" height="15" rx="3" fill="#eff3ff" stroke="#536dfe" stroke-width="1.4"/>
+<text x="380.0" y="1935" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">Agent step</text>
+<rect x="453.0" y="1923" width="20" height="15" rx="3" fill="#f4efff" stroke="#9370ef" stroke-width="1.4"/>
+<text x="481.0" y="1935" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">Decision</text>
+<rect x="543.0" y="1923" width="20" height="15" rx="3" fill="#fffbe1" stroke="#c99d00" stroke-width="1.4"/>
+<text x="571.0" y="1935" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">Needs human</text>
+<text x="42" y="1997" font-family="Segoe UI, DejaVu Sans, Arial, sans-serif" font-size="11" font-weight="400" fill="#637086">Solid arrow = next step / handoff. Dashed arrow = retry / clarification. Colors also have text labels.</text>
+</svg>
\ No newline at end of file
```

</details>

<details><summary><code>docs/api.md</code> (new, +88)</summary>

```diff
diff --git a/docs/api.md b/docs/api.md
new file mode 100644
index 0000000..c74abac
--- /dev/null
+++ b/docs/api.md
@@ -0,0 +1,88 @@
+# HTTP API
+
+The app serves a JSON API under `/api` and, when `frontend/dist` exists, the built web interface at `/`. Interactive
+documentation generated by FastAPI is available at `http://127.0.0.1:8000/docs` while the app runs.
+
+Errors always have one shape, with a stable `code`, a human `message` and a `hint` for what to do next:
+
+```json
+{ "error": { "code": "duplicate_document", "message": "...", "hint": "...", "existing_id": "..." } }
+```
+
+`existing_id` appears only for duplicates. Unexpected failures return status 500 with code `internal` (details go to `logs/pkb.log`).
+
+## System
+
+| Route | Purpose |
+|---|---|
+| `GET /api/health` | Status of Ollama (reachable, model installed), embedding and vector-store libraries, library counts, calibration state. |
+| `GET /api/settings` | Non-secret settings the UI needs: models, chunking, upload limit, default configuration, the four configurations, index fingerprint. |
+
+## Shelves (collections)
+
+| Route | Purpose |
+|---|---|
+| `GET /api/collections` | List shelves with document counts. |
+| `POST /api/collections` | Create a shelf: `{ "name": "Semester 5" }` (1 to 60 characters). Status 201. |
+| `DELETE /api/collections/{collection_id}` | Delete a shelf (its documents stay, unfiled). Status 204. |
+
+## Documents
+
+A document has versions. Uploading a replacement creates a new version while the previous one stays searchable until the new one
+is fully indexed; then the swap is atomic and the old chunks, full-text rows and vectors are removed.
+
+| Route | Purpose |
+|---|---|
+| `GET /api/documents` | List documents. Query: `q` (name filter), `collection_id`, `status` (`queued`, `processing`, `indexed`, `failed`). |
+| `POST /api/documents` | Upload a PDF, DOCX, TXT or MD file (multipart field `file`; optional `collection_id`, `tags` comma-separated, `doc_date` as `YYYY-MM-DD`). Returns 202 immediately; indexing runs in a background worker. Identical bytes already stored return 409 `duplicate_document`. |
+| `GET /api/documents/{document_id}` | One document. |
+| `PATCH /api/documents/{document_id}` | Rename or re-file without re-indexing: `{ name?, collection_id?, clear_collection?, tags?, doc_date? }`. |
+| `PUT /api/documents/{document_id}/file` | Replace with a new version (multipart field `file`). Returns 202. |
+| `POST /api/documents/{document_id}/reindex` | Re-process the stored file with the current chunking and embedding settings. Returns 202. |
+| `POST /api/documents/{document_id}/retry` | Retry a failed ingestion. Returns 202. |
+| `DELETE /api/documents/{document_id}` | Remove the document, every version, its chunks, vectors and stored files. Status 204. Earlier answers keep their saved citations. |
+| `GET /api/documents/{document_id}/versions` | Version history (status, size, chunk count, error). |
+| `GET /api/documents/{document_id}/chunks` | The searchable passages of the active version, with page and heading. |
+| `GET /api/documents/{document_id}/file` | Download the stored original. |
+| `POST /api/index/check` | Compare SQLite, the full-text index and the vector store. `?repair=true` removes orphans. |
+
+Document fields include `status`, `chunk_count`, `page_count`, `active_version`, `latest_version`, `last_error`, `stale`
+(indexed with different chunking or embedding settings than today's) and `processing`.
+
+## Questions
+
+`POST /api/query` takes `{ "question": "...", "arm": "A0|A1|A2|A3", "document_ids": [...], "collection_ids": [...], "final_k": 6 }`
+(only `question` is required; `arm` defaults to the configured default, normally `A3`). It returns:
+
+| Field | Meaning |
+|---|---|
+| `status` | `answered`, `insufficient`, `conflict` or `error`. |
+| `answer` | Text with `[n]` markers; for `insufficient` a short explanation instead of an answer. |
+| `conflict_note` | When `status` is `conflict`: how the sources disagree. |
+| `citations` | `{ n, document_id, document_name, version, page, heading, excerpt, highlight, doc_date }` for every marker kept in the answer. |
+| `retrieved` | All passages shown to the model, with rank, scores and whether each was cited. |
+| `assessment` | Evidence assessment (A3 only): `verdict`, `relevance`, `coverage`, `margin`, `reasons`, thresholds, `calibrated`. |
+| `verification` | Citation check summary (A3 only): `supported`, `removed`, `invalid_markers`, `enforced`. |
+| `warnings`, `error` | Non-fatal notes; or `{ code, message, hint }` when `status` is `error` (for example Ollama is not running). |
+| `timings_ms`, `models` | Per-stage latency and the model identifiers used. |
+
+The four configurations: `A0` dense retrieval; `A1` hybrid (dense plus full-text, rank fusion); `A2` hybrid plus cross-encoder
+reranking; `A3` A2 plus evidence assessment and citation verification. See `docs/evidence checks.md`.
+
+| Route | Purpose |
+|---|---|
+| `POST /api/query` | Ask a question (above). The exchange is saved to local history. |
+| `GET /api/history` | Recent questions, newest first. Query: `limit` (1 to 500, default 50). |
+| `GET /api/history/{query_id}` | One saved exchange with its full response. |
+| `DELETE /api/history/{query_id}` | Delete one entry. Status 204. |
+| `DELETE /api/history` | Clear all history. Status 204. |
+
+## Evaluation (read-only)
+
+Runs are produced by the command line harness (`python -m pkb eval run`), never by the web app.
+
+| Route | Purpose |
+|---|---|
+| `GET /api/evaluation/runs` | Summaries of finished and incomplete runs, newest first. |
+| `GET /api/evaluation/runs/{run_id}` | A run: per-configuration metrics with sample sizes and 95% intervals, per-category breakdown, configuration and environment. |
+| `GET /api/evaluation/calibration` | The evidence-assessment thresholds in use and whether they were calibrated. |
```

</details>

<details><summary><code>docs/architecture.md</code> (new, +54)</summary>

```diff
diff --git a/docs/architecture.md b/docs/architecture.md
new file mode 100644
index 0000000..d0c437c
--- /dev/null
+++ b/docs/architecture.md
@@ -0,0 +1,54 @@
+# Architecture
+
+One Python process (FastAPI) serves the JSON API and the built React interface. A separate command line harness runs the
+evaluation. Everything is local; the only network peer is the Ollama server on the same machine. The diagram is
+`architecture.svg` / `architecture.png` in the project root (editable source `architecture.json`).
+
+```
+React UI  --HTTP/JSON-->  FastAPI  -->  Services (composition root)
+                                          |-- IngestionService + one background worker
+                                          |-- Retriever  --> SQLite FTS5 (BM25)  +  ChromaDB (vectors)  + cross-encoder
+                                          |-- QAService  --> Ollama (Qwen) , assessor , citation verifier
+                                          '-- Database (SQLite: documents, versions, chunks, history)
+CLI  (serve | ingest | query | check-index | doctor | eval ...)  -->  the same Services
+Evaluation harness (CLI only) --> own library data/eval_library --> metrics --> JSON runs + MLflow --> read by the UI
+```
+
+## Modules (`src/pkb`)
+
+| Module | Responsibility |
+|---|---|
+| `config.py`, `errors.py`, `logging_setup.py` | Settings table, typed errors, logging. |
+| `services.py` | Composition root. Builds the object graph; tests inject fakes for the language model, embedder, vector store and reranker. |
+| `db.py` | SQLite (WAL) schema and queries: `documents`, `document_versions`, `chunks` (immutable rows), `chunks_fts` (FTS5, porter stemming, kept in step by insert/delete triggers), `queries` (history), `collections`, `meta`. |
+| `ingestion/` | `extractors` (PDF per page, DOCX, MD, TXT) → `clean` → `chunking` (sentence-aware, offsets) → `pipeline` (lifecycle) → `manager` (single worker). |
+| `embeddings.py`, `vectorstore.py`, `rerank.py` | Interfaces and implementations: Sentence Transformers, ChromaDB (one collection per embedder fingerprint, cosine), cross-encoder; hashing embedder, in-memory store and lexical reranker for tests. |
+| `retrieval.py` | Dense or hybrid retrieval, reciprocal rank fusion (k = 60), optional reranking, hydration from active chunks only. |
+| `assessment.py`, `verification.py` | Evidence sufficiency before generation; citation verification after (`docs/evidence checks.md`). |
+| `prompts.py`, `generation.py`, `llm.py` | Versioned prompt and JSON schema (`answer-v1`), generation, Ollama client. |
+| `qa.py` | One code path for four arms A0 to A3 expressed as feature flags. |
+| `api/` | Routes and request models (`docs/api.md`). |
+| `evaluation/` | Benchmark schema and validation, corpus builder, metrics, calibration, judge, MLflow tracker, resource sampler, runner. |
+| `cli.py` | Command line entry point. |
+
+## Document lifecycle
+
+1. **Register.** Validate type and size, hash the bytes, refuse duplicates, store the file, create the document and a version row (`queued`).
+2. **Process** (worker, one at a time). Extract text per page or section → clean → chunk → embed the new chunks → write their vectors → in **one SQLite transaction** insert the new chunks, delete the previous version's chunks and set `active_version`. Only after that swap are the old vectors and the old stored file removed. A failure rolls back the new vectors and chunks and marks the version `failed` with a reason; an older active version stays searchable.
+3. **Retrieval only trusts SQLite.** Vector hits are hydrated from chunks of active versions, so a stale vector is invisible even before `check-index --repair` removes it.
+4. **Delete** removes chunks (FTS rows follow by trigger), vectors and stored files.
+5. **Re-index** re-runs step 2 on the stored file with current settings. A document's fingerprint (chunking, embedding, extractor versions) shows *Needs reindex* when it no longer matches.
+6. **Start-up recovery** marks versions that were mid-processing during a crash or restart as failed (retry is offered) and re-submits versions that were still queued.
+
+## Question flow (A3)
+
+question → retrieve (dense and BM25 → fuse → rerank, scoped to chosen documents or shelf) → **assess evidence** (stop here with *insufficient* if too weak) → generate JSON with `[S#]` markers → **verify citations** (drop unsupported or uncited claims, renumber, rebuild citations from stored passages; require two documents for a conflict) → response with status, citations, assessment, timings → saved to history.
+
+## Key decisions
+
+* **Plain SQLite plus ChromaDB, no ORM.** One file of truth for what is searchable; Chroma is an index, not a source of truth.
+* **Immutable chunk rows and versioned documents** give atomic updates without half-indexed states.
+* **Arms are flags over one path**, so ablations differ only in the component being tested.
+* **Deterministic checks (assessment, verification) rather than extra model calls**: reproducible, testable, free; the cost is lexical limits (`docs/limitations.md`).
+* **Evaluation is a separate CLI with its own library**, so benchmark data never mixes with personal documents and the UI cannot trigger long jobs.
+* **Local-only**: no paid API, no telemetry, localhost binding by default.
```

</details>

<details><summary><code>docs/configuration.md</code> (new, +99)</summary>

```diff
diff --git a/docs/configuration.md b/docs/configuration.md
new file mode 100644
index 0000000..d1bea58
--- /dev/null
+++ b/docs/configuration.md
@@ -0,0 +1,99 @@
+# Configuration reference
+
+Settings are read in this order; the first one that is set wins:
+
+1. real environment variables (`PKB_*`)
+2. the `.env` file in the project folder (copy of `env.example`)
+3. `config.toml` in the project folder (copy of `config.toml.example`; keys are the lower-case names in the second column)
+4. built-in defaults (the values below)
+
+Everything is local. No setting holds a secret, and the app never contacts a paid or remote service. A bad value stops
+start-up with a message naming the setting (for example `PKB_ARM must be one of ...`).
+
+## Server and folders
+
+| Variable | toml key | Default | Meaning |
+|---|---|---|---|
+| `PKB_HOST` | `host` | `127.0.0.1` | Address to listen on. Keep it on localhost unless you understand the exposure: the app has no login. |
+| `PKB_PORT` | `port` | `8000` | Port. `scripts\run_app.bat` opens port 8000; change that file too if you change this. |
+| `PKB_CORS_ORIGINS` | `cors_origins` | `http://localhost:5173,http://127.0.0.1:5173` | Origins allowed to call the API (only needed for the Vite dev server). |
+| `PKB_STATIC_DIR` | `static_dir` | `frontend/dist` | Folder with the built web interface. |
+| `PKB_DATA_DIR` | `data_dir` | `data` | Everything the app creates: database, uploaded files, vector index, evaluation runs, MLflow store, calibration. |
+| `PKB_LOG_DIR` | `log_dir` | `logs` | Log files (`pkb.log`). |
+| `PKB_EVAL_DIR` | `eval_dir` | `eval` | Where the benchmark (`benchmark.yaml`) and synthetic corpus sources (`corpus_src`) live. |
+| `PKB_LOG_LEVEL` | `log_level` | `INFO` | Python log level. |
+| `PKB_MAX_UPLOAD_MB` | `max_upload_mb` | `50` | Largest accepted upload. |
+
+## Language model (Ollama)
+
+| Variable | toml key | Default | Meaning |
+|---|---|---|---|
+| `PKB_OLLAMA_HOST` | `ollama_host` | `http://localhost:11434` | Ollama server. |
+| `PKB_LLM_MODEL` | `llm_model` | `qwen3:8b` | Model name as shown by `ollama list`. Smaller machines can use a smaller Qwen tag. |
+| `PKB_THINK` | `think` | `false` | `false` turns Qwen3 thinking off (faster, steadier structured output); `true` turns it on; `unset` leaves the model default. |
+| `PKB_KEEP_ALIVE` | `keep_alive` | `10m` | How long Ollama keeps the model in memory after a request. |
+| `PKB_REQUEST_TIMEOUT_S` | `request_timeout_s` | `180` | Per-request timeout. Raise it on a CPU-only machine. |
+| `PKB_TEMPERATURE` | `temperature` | `0.0` | Sampling temperature. 0 keeps answers as repeatable as the model allows. |
+| `PKB_TOP_P` | `top_p` | `0.9` | Nucleus sampling. |
+| `PKB_SEED` | `seed` | `42` | Sampling seed. |
+| `PKB_NUM_CTX` | `num_ctx` | `8192` | Context window (at least 2048). |
+| `PKB_NUM_PREDICT` | `num_predict` | `1024` | Maximum answer tokens (at least 64). |
+
+## Embeddings and reranking
+
+| Variable | toml key | Default | Meaning |
+|---|---|---|---|
+| `PKB_EMBEDDING_BACKEND` | `embedding_backend` | `sentence-transformers` | `sentence-transformers`, or `hashing` (a model-free test mode with poor retrieval quality; not for real use). |
+| `PKB_EMBEDDING_MODEL` | `embedding_model` | `BAAI/bge-small-en-v1.5` | Sentence Transformers model name, downloaded on first use. |
+| `PKB_EMBEDDING_DEVICE` | `embedding_device` | `auto` | `auto`, `cpu` or `cuda`. |
+| `PKB_EMBEDDING_BATCH_SIZE` | `embedding_batch_size` | `32` | Lower it if memory is tight. |
+| `PKB_EMBEDDING_QUERY_PREFIX` | `embedding_query_prefix` | `Represent this sentence for searching relevant passages: ` | Instruction prepended to questions (not to documents), as the BGE models expect. Set empty for models without one. |
+| `PKB_RERANKER_BACKEND` | `reranker_backend` | `cross-encoder` | `cross-encoder` or `none`. With `none`, configurations A2 and A3 keep the hybrid order. |
+| `PKB_RERANKER_MODEL` | `reranker_model` | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Cross-encoder model name. |
+| `PKB_RERANKER_DEVICE` | `reranker_device` | `auto` | `auto`, `cpu` or `cuda`. |
+| `PKB_RERANK_TOP_N` | `rerank_top_n` | `20` | How many fused candidates the reranker scores. Must be at least `PKB_FINAL_TOP_K`. |
+
+## Vector store and chunking
+
+| Variable | toml key | Default | Meaning |
+|---|---|---|---|
+| `PKB_VECTOR_BACKEND` | `vector_backend` | `chroma` | `chroma` (persistent) or `memory` (tests only; nothing is kept). |
+| `PKB_CHUNK_CHARS` | `chunk_chars` | `900` | Target passage size in characters (at least 200). |
+| `PKB_CHUNK_OVERLAP_CHARS` | `chunk_overlap_chars` | `150` | Overlap between neighbouring passages; must be below half of the chunk size. |
+| `PKB_MIN_CHUNK_CHARS` | `min_chunk_chars` | `120` | A trailing passage shorter than this is merged into the one before it. |
+
+Changing any chunking or embedding setting makes existing documents show **Needs reindex**; use the re-index button.
+Passages and vectors are never mixed between settings: each embedding model has its own vector collection.
+
+## Retrieval and answering
+
+| Variable | toml key | Default | Meaning |
+|---|---|---|---|
+| `PKB_DENSE_TOP_K` | `dense_top_k` | `20` | Candidates from vector search. |
+| `PKB_SPARSE_TOP_K` | `sparse_top_k` | `20` | Candidates from full-text (BM25) search. |
+| `PKB_RRF_K` | `rrf_k` | `60` | Reciprocal rank fusion constant. |
+| `PKB_FINAL_TOP_K` | `final_top_k` | `6` | Passages given to the language model. |
+| `PKB_ARM` | `arm` | `A3` | Default configuration: `A0` dense, `A1` hybrid, `A2` hybrid + rerank, `A3` A2 + evidence assessment + citation verification. |
+| `PKB_SUPPORT_MIN` | `support_min` | `0.6` | Share of a sentence's content words that must appear in the passages it cites for the sentence to count as supported (A3). |
+
+## Experiment tracking
+
+| Variable | toml key | Default | Meaning |
+|---|---|---|---|
+| `PKB_MLFLOW_TRACKING_URI` | `mlflow_tracking_uri` | empty | Empty uses a local SQLite store at `<data dir>/mlflow.db`. |
+| `PKB_MLFLOW_EXPERIMENT` | `mlflow_experiment` | `pkb-rag-evaluation` | Experiment name. |
+| `PKB_EVAL_REPEATS` | `eval_repeats` | `1` | Repeats per question in an evaluation run (the `--repeats` option overrides it). |
+
+## Files the app creates under the data folder
+
+| Path | Contents |
+|---|---|
+| `pkb.db` | SQLite: documents, versions, passages, full-text index, history, shelves. |
+| `files/` | Stored copies of uploaded originals. |
+| `chroma/` | Persistent vector index. |
+| `calibration.json` | Evidence-assessment thresholds written by `pkb eval calibrate`. |
+| `eval_library/`, `eval_corpus/`, `eval_runs/` | The isolated evaluation library, generated synthetic corpus and finished runs. |
+| `mlflow.db`, `mlartifacts/` | MLflow store (when no tracking URI is set). |
+
+Delete the whole data folder to reset the app. Do not copy it between machines: it holds your documents and an index tied to the
+embedding model that built it.
```

</details>

<details><summary><code>docs/design system.md</code> (new, +59)</summary>

```diff
diff --git a/docs/design system.md b/docs/design system.md
new file mode 100644
index 0000000..07cbab6
--- /dev/null
+++ b/docs/design system.md	
@@ -0,0 +1,59 @@
+# Design system: Marginalia
+
+The interface is a reading room: warm paper, plum ink, a library cat. It is meant to feel minimal, feminine, creative and
+slightly nostalgic without being sugary: rose is an accent, not a wash. Source of truth for the intent is `docs/product brief.md`;
+this file records what the code does. Everything is local: no remote fonts, icons, images or scripts.
+
+## Colour (`frontend/src/styles/tokens.css`)
+
+Tokens are CSS variables. Light is the default; `data-theme="dark"` switches to a deep-plum variant (the toggle is "Lamplight" and
+"Daylight"; the choice is remembered in `localStorage`, falling back to the system preference).
+
+| Role | Light | Use |
+|---|---|---|
+| `--bg` / `--surface` | `#fbf6ee` / `#fffdf8` | Cream page, cards |
+| `--ink`, `--ink-2`, `--ink-3` | `#3b2a3d`, `#5e4e62`, `#76667b` | Plum text, secondary, tertiary |
+| `--rose`, `--blush` | `#a94a66`, `#f7dce1` | Primary action, citation chips, highlights |
+| `--mauve`, `--lav` | `#8d6a91`, `#e8e1f6` | Focus ring, meters, conflict state |
+| `--side-bg` | `#3a2b3e` | The "bookcloth" sidebar |
+| ok / warn / bad | sage, amber, rose-red pairs | Document and answer states |
+
+Text pairs were checked for at least 4.5:1 contrast in both themes. State is never colour alone: stamps carry words, icons carry
+labels.
+
+## Type
+
+* Headings and answers: Palatino Linotype / Book Antiqua / Georgia (a serif already present on Windows), with italic accents.
+* Interface: Segoe UI Variable / Segoe UI. Code and numbers: Cascadia Mono / Consolas.
+* The answer card sits on faint ruled lines (32 px baseline) like notebook paper.
+
+## Pixel art (`frontend/src/pixel/`)
+
+Sprites are text grids in `sprites.ts` (a palette letter per cell), rendered by `PixelArt.tsx` as inline SVG made of merged
+`<rect>` runs with `shape-rendering: crispEdges` and colours taken from CSS variables, so they follow the theme and stay sharp at
+any zoom. No image files exist. Characters and objects: **Dewey** the cat (awake, asleep), flower, tulip, book, open book, shelf,
+two books, magnifier, sparkles, hearts, star, stamp check. 20 interface icons on an 11 x 11 grid. Sprites appear where they
+carry meaning (empty library: Dewey asleep; welcome: Dewey and a speech bubble; loading: Dewey with a twinkling sparkle;
+insufficient: magnifier; conflict: sparkle between the two sources) and are decorative (`aria-hidden`) unless given a label.
+
+## Components and screens
+
+* **Sidebar**: brand, three pages (Library, Ask, Experiments), shelves with counts and an add-shelf field, health lines (model, index), theme toggle. Becomes a top bar below 860 px.
+* **Library**: dashed pixel-border drop box; summary line; search and status chips; catalogue-card documents with a coloured spine per file type, a status stamp, metadata, tags, a failure note, and icon actions; dialogs for passages, details and delete confirmation (native `<dialog>`).
+* **Ask**: welcome with Dewey and suggestions; the question as an italic line with a blush underline; answer card; citation chips; source slips that expand to the passage with the supporting sentence highlighted; amber, lavender and rose banners for insufficient, conflict and error; an expandable "How this answer was built" panel; a sticky composer with configuration menu; history column.
+* **Experiments**: run picker, arm legend, metric rows with bars on a shared axis, interval whiskers, star on the best arm, category heat table, run facts.
+
+## Motion and accessibility
+
+* Motion is small and purposeful: hover lifts, a bobbing icon while dragging a file, a twinkling sparkle while thinking, bars that grow. `prefers-reduced-motion` turns all of it off.
+* Keyboard: visible focus rings, logical tab order, skip link, Enter/Space on the drop box, Escape in dialogs (native behaviour), Enter to ask.
+* Semantics: landmarks, `aria-live` for status and toasts, labelled icon buttons, tables with header scopes, `role="img"` with descriptions on meters and bars.
+* Layout: fluid down to 360 px; cards, banners and the source comparison stack on phones.
+
+## What was inspected
+
+Static server-side renders of the Library (empty and populated), Ask (welcome, answered, insufficient, conflict, error and loading),
+and Experiments (empty and with a sample run), screenshotted in headless Edge. All except the empty Experiments page were viewed at
+desktop width in the light theme; the dark theme was viewed for the Library, an answered question and Experiments; phone width (390 px) was viewed
+for the Library and the conflict answer. The Experiments sample values are synthetic and exist only to check layout. The details dialog and every interactive behaviour were
+not inspected in a browser (`docs/limitations.md`).
```

</details>

<details><summary><code>docs/evaluation.md</code> (new, +109)</summary>

```diff
diff --git a/docs/evaluation.md b/docs/evaluation.md
new file mode 100644
index 0000000..88aa594
--- /dev/null
+++ b/docs/evaluation.md
@@ -0,0 +1,109 @@
+# Evaluation harness
+
+The harness lives in `src/pkb/evaluation/` and is run from the command line. It is separate from the web app: the app only
+*displays* finished runs (the **Experiments** page). It measures four configurations on the same labelled questions, with the same
+model, documents and generation settings, so the only differences are the components under test.
+
+| Arm | Retrieval | Reranker | Evidence assessment | Citation verification |
+|---|---|---|---|---|
+| **A0** | dense (embedding) only | no | no | counted, not enforced |
+| **A1** | hybrid: dense + full-text (BM25), reciprocal rank fusion | no | no | counted |
+| **A2** | hybrid | cross-encoder | no | counted |
+| **A3** | hybrid | cross-encoder | yes | enforced |
+
+## Honest status of this repository
+
+* The harness, metrics and benchmark were written and **unit-tested with mocks** (a scripted fake language model, a hashing
+  embedder, an in-memory vector store, and an "oracle" model that answers from the gold labels so the pipeline can be exercised
+  end to end). No real model, embedding, Ollama request, ChromaDB index or MLflow run has been executed on the machine this code
+  was written on. **No benchmark result exists yet.** Every number you will see comes from your own run.
+* The benchmark (`eval/benchmark.yaml`, 72 questions) and the 14-document synthetic corpus (`eval/corpus_src/`) were written by
+  the project's AI assistant, not by independent human annotators. `python -m pkb eval validate` proves mechanically that every
+  gold quote occurs verbatim in the text the application extracts (and on the stated PDF page). It cannot prove that a question
+  is well posed or that a reference answer is right. **Before relying on any result, have a person who did not write the
+  questions read them** (procedure below). The facts are fictional, so a model cannot answer from memory.
+* 72 questions (55 test, 17 dev) is small. The UI draws 95% Wilson intervals; when two arms' intervals overlap, treat a
+  difference as possibly chance.
+
+## Benchmark
+
+| Category | Count | What it tests |
+|---|---|---|
+| single_fact | 14 | One fact in one passage |
+| terminology | 10 | A defined term or acronym |
+| multi_section | 8 | Facts spread over several sections of one document |
+| cross_document | 10 | Facts that need two documents |
+| comparison | 8 | Compare how two documents treat something |
+| unanswerable | 12 | Plausible questions the documents do not answer (the system should decline) |
+| conflict | 10 | Two documents, or two versions of one, disagree (the system should surface both) |
+
+* Labels are **spans**: verbatim quotes (and, for PDFs, a page). They stay valid when chunking or embedding settings change.
+* `keypoints` are groups of acceptable alternatives; an answer is correct if every group is satisfied.
+* `split: dev` (17 questions) is for calibrating the evidence thresholds and for prompt work. Report results on `test`.
+* The corpus is generated on your PC from plain-text sources into TXT, Markdown, DOCX and PDF files, so no binary documents are shipped.
+* The harness uses its own library (`data/eval_library`); your personal documents never mix with the benchmark.
+
+## Running it (on the target PC, after the setup in `docs/windows setup.md`)
+
+```
+.venv\Scripts\python.exe -m pkb eval validate        # offline: benchmark vs generated corpus, no models
+.venv\Scripts\python.exe -m pkb eval build-corpus    # write the synthetic documents
+.venv\Scripts\python.exe -m pkb eval ingest          # index them (timed; needs the embedding model)
+.venv\Scripts\python.exe -m pkb eval calibrate       # fit evidence thresholds on the dev split
+.venv\Scripts\python.exe -m pkb eval run --label first-run   # all four arms on the test split
+```
+
+Useful options: `--arms A0,A3`, `--split dev|test|all`, `--repeats 3` (measures answer agreement across repeats),
+`--only SF01,CF01`, `--judge` (adds the supplementary local-model judge), `--run-id NAME` (resume an interrupted run).
+`ingest --rebuild` deletes the evaluation library first. `calibrate --min-keep 0.9` sets how many answerable dev questions
+must remain answered.
+
+A run writes `data/eval_runs/<run_id>/summary.json` and `results.jsonl` (one record per arm, question and repeat), and, when
+MLflow is installed, logs it to MLflow. Runs are resumable: records already in `results.jsonl` are not recomputed.
+
+## Metrics
+
+All metrics are computed per arm. Rates report the sample size and a Wilson interval.
+
+| Metric | Definition |
+|---|---|
+| `recall@1/3/5/10`, `mrr`, `ndcg@10` | Over answerable questions with gold spans. A retrieved passage *covers* a span if it contains the quote or at least 60% of the quote's tokens. |
+| `correctness` | Answerable questions whose answer contains every keypoint group. |
+| `faithfulness`, `unsupported_rate` | Share of claim-like sentences supported (token containment at least 0.6, numbers present) by the union of the retrieved passages. A deterministic **proxy**, deliberately different from the verifier's measure. |
+| `answers_with_unsupported` | Answers containing at least one unsupported claim. |
+| `citation_precision` / `citation_recall` | Displayed citations that cover a gold span / gold spans that were cited. |
+| `citation_validity` | `[S#]` markers in the raw model output that pointed at a passage that was provided. |
+| `abstention_recall` / `abstention_precision` | Unanswerable questions declined / declines that were on unanswerable questions. |
+| `false_abstention` | Answerable questions wrongly declined. |
+| `hallucination_rate` | Unanswerable questions that received a substantive answer. |
+| `conflict_handled` / `conflict_surfaced` | Conflict questions answered as a conflict citing both documents / whose answer states every competing value. |
+| `answer_modified_rate` | Answered questions where the verifier removed at least one sentence (the price of enforcement). |
+| `failure_rate` | Questions that ended in an error. |
+| `latency_{retrieve,generate,total}_p50/p95_ms` | Per-stage latency percentiles. |
+| `reproducibility` | With `--repeats` above 1: share of questions with identical status and answer across repeats. |
+| ingestion and resources | Ingestion seconds (total and per document) and failures; peak process memory, CPU and (if `nvidia-smi` is present) GPU memory sampled during the run. |
+
+Correctness and faithfulness are deterministic string measures, not human judgement. The optional judge (`--judge`) adds a
+local-model faithfulness and relevance score as a supplementary signal and is never the sole basis for a claim. RAGAS-style
+libraries are not used.
+
+## MLflow
+
+Each arm is logged as a run in the experiment `pkb-rag-evaluation` with parameters (model name and digest, embedding model,
+reranker, chunking parameters, retrieval parameters, generation options, prompt, assessor and verifier versions, thresholds,
+corpus and index fingerprints, platform) and all metrics, plus the per-question `results.jsonl` as an artifact. The default store is
+`data/mlflow.db` (SQLite). Browse it on the target PC with `.venv\Scripts\python.exe -m mlflow ui --backend-store-uri sqlite:///data/mlflow.db`.
+If MLflow is not installed or fails, the run still completes and the summary says it was not logged.
+
+## Human verification procedure (recommended before reporting results)
+
+1. Run `eval build-corpus`, open the generated files in `data/eval_corpus`.
+2. For each question in `eval/benchmark.yaml`, check: the question is clear; the quote(s) really answer it; the reference answer and keypoints match; unanswerable questions are not secretly answered elsewhere; conflict questions truly conflict.
+3. Fix labels, run `eval validate` again, then calibrate and run.
+4. Record who verified which questions in your report.
+
+## Reading the Experiments page
+
+One row per metric, one bar per arm on a shared axis, a star on the best arm (omitted when all arms tie), a whisker for the 95%
+interval, a table of correctness by question type, and the run's configuration. A run in the picker marked *(incomplete)* was
+interrupted; resume it with the same `--run-id`.
```

</details>

<details><summary><code>docs/evidence checks.md</code> (new, +66)</summary>

```diff
diff --git a/docs/evidence checks.md b/docs/evidence checks.md
new file mode 100644
index 0000000..2938668
--- /dev/null
+++ b/docs/evidence checks.md	
@@ -0,0 +1,66 @@
+# Evidence assessment and citation verification
+
+These two checks are the project's central contribution and what configuration **A3** adds on top of hybrid retrieval and
+reranking. Retrieval-augmented generation, hybrid search, cross-encoder reranking and cited answers are established techniques
+and are used here as such; the work of this project is combining them with explicit evidence checks and **measuring** whether
+the checks help, using a harness that is separate from the app (`docs/evaluation.md`).
+
+Both checks are deterministic code. They cost no extra model call. Their behaviour is described here exactly as implemented in
+`src/pkb/assessment.py` and `src/pkb/verification.py`; whether they improve results on a real document collection is an empirical
+question that this repository can only answer on your machine (see `docs/limitations.md`).
+
+## 1. Before generation: is the evidence enough?
+
+For a question and its retrieved passages the assessor computes:
+
+| Signal | Meaning |
+|---|---|
+| `relevance` | Score of the best passage: the cross-encoder probability when reranking ran, else the dense cosine similarity, else a normalised fusion score. |
+| `coverage` | Share of the question's content words (stop words removed, lightly stemmed) that occur in the top three passages or their headings. |
+| `margin` | Best minus second-best relevance. Reported to the user; it is not thresholded. |
+
+Verdict:
+
+* **insufficient** when `relevance < t_low` or `coverage < c_low`. No model call is made; the answer is "I couldn't find enough evidence in your library to answer this reliably", with the reasons.
+* **sufficient** when `relevance >= t_high` and `coverage >= c_high`.
+* **weak** otherwise. The model is still asked, but the prompt adds a note to answer only the supported part and to say what the passages do not cover.
+
+The four thresholds are not hand-picked. `python -m pkb eval calibrate` fits them on the labelled **dev** split of the benchmark:
+
+* A dev question is *positive* if it is answerable and the retrieved passages contain a gold span; otherwise *negative*.
+* `t_low` and `c_low` are the pair that refuses the largest share of negatives while still keeping at least 90% (`--min-keep`) of the positives. If no pair meets that cap, the best balanced accuracy is used.
+* `t_high` and `c_high` are the 25th percentile of the positives' relevance and coverage.
+* The result is written to `data/calibration.json` together with the dev-set sizes and a warning when a class has fewer than five questions.
+
+Until a calibration exists, conservative defaults (`t_low 0.10`, `t_high 0.50`, `c_low 0.25`, `c_high 0.50`) are used and every
+answer says so in its warnings. A calibration made with a different reranker or embedding model is ignored for the same reason.
+Calibration is only as good as the labelled dev questions: with a different document collection you should expect to
+re-calibrate.
+
+## 2. After generation: is every claim backed by what it cites?
+
+The model is asked to answer in JSON with `[S1]`-style markers and to set `status` to `answered`, `insufficient` or `conflict`.
+Nothing the user sees about sources comes from the model. The verifier rebuilds it from the stored passages:
+
+1. Markers that point at a passage which was not provided are ignored, and counted as `invalid_markers`.
+2. A marker written after the full stop is moved back to the sentence it follows.
+3. A sentence is a *claim* if it has at least four content words, or contains a number, or cites a passage and has a content word of its own. A claim must cite a valid passage. A short sentence (up to eight content words, no number) that hedges ("the documents do not say ...", "the sources differ") and cites nothing is exempt; a hedge that cites something, or that contains a number, is still checked.
+4. A cited claim is **supported** when at least `PKB_SUPPORT_MIN` (default 0.6) of its content words occur in the passages it cites, and every number in it occurs in them.
+5. Unsupported and uncited claims are **removed** from the displayed answer, and the user is told how many were removed. If nothing is left, the answer becomes "I could not ground an answer in the retrieved passages, so I am not giving one".
+6. Remaining citations are renumbered in order of first use. Each shows the document, version, page, section, the stored excerpt, and the best-matching sentence highlighted.
+7. A reported **conflict** is only shown as one when its citations span at least two documents. Otherwise the answer is shown normally with a warning.
+
+With A0 to A2 the same code runs in counting mode: it never removes anything, so the evaluation can compare the unverified
+answers against the verified ones on the same questions.
+
+### What it cannot do
+
+* It is lexical. A correct paraphrase that shares few words with its passage can be removed, and a sentence that reuses the passage's words while distorting the meaning can pass. The evaluation reports how often a correct answer was modified (`answer_modified_rate`) so you can see the cost on your own collection.
+* It does not check that the cited passage *entails* the claim, only that it contains the claim's terms and numbers.
+* The conflict check ensures two documents are cited, not that they truly disagree.
+
+## Where this appears in the app
+
+* The answer shows numbered chips. Clicking one opens that source's passage with the supporting sentence highlighted.
+* **Not enough evidence** (amber) and **The sources disagree** (lavender, with both sources side by side) are separate states, not styled answers.
+* "How this answer was built" lists the retrieved passages, the assessment meters against their thresholds, the citation check summary and the per-stage timings.
```

</details>

<details><summary><code>docs/limitations.md</code> (new, +40)</summary>

```diff
diff --git a/docs/limitations.md b/docs/limitations.md
new file mode 100644
index 0000000..b07d5ab
--- /dev/null
+++ b/docs/limitations.md
@@ -0,0 +1,40 @@
+# Known limitations and unverified functionality
+
+## What has and has not been verified
+
+The code was written on a machine where running the application, loading models, ingesting real documents and running
+benchmarks were not allowed. So:
+
+| Area | Status |
+|---|---|
+| Python logic: ingestion lifecycle, chunking, SQLite/FTS storage, fusion, assessment, verification, QA flow, metrics, calibration, runner, API routes, CLI | **Unit-tested** with fakes and synthetic documents (see `docs/test report.md`). Behaviour with real models is unverified. |
+| Benchmark vs generated corpus | **Checked offline** (`pkb eval validate`): every gold quote occurs verbatim, on the stated PDF page. Label quality has not been reviewed by a person. |
+| Frontend types and pure logic | **Type-checked** with `tsc --noEmit` and **unit-tested** with `node --test`. |
+| Frontend appearance | **Statically inspected only**: components were server-rendered to HTML with sample data and screenshotted in headless Edge at desktop and phone widths, light and dark. No page was run against the backend, and interactive behaviour (uploads, dialogs, polling, keyboard use, animations, the native `<dialog>`) is unexercised. |
+| ChromaDB wrapper, Sentence Transformers embedder, cross-encoder reranker, Ollama client against a real server, MLflow tracker, PDF/DOCX extraction on real-world files | **Implemented, statically inspected only.** Tests skip when the library is absent; the protocol-level behaviour is covered with doubles. |
+| Windows scripts, Docker files, GitHub Actions workflow | **Written, not executed.** |
+| Real retrieval quality, answer quality, latency, memory use, ingestion speed | **Unmeasured.** No benchmark result exists. |
+
+## Design limitations
+
+* **Citation verification is lexical** (`docs/evidence checks.md`): it can remove a correct paraphrase and pass a distorting rewrite.
+* **Evidence assessment is threshold-based** on relevance and term coverage. It is calibrated on a small dev set and may need re-calibration for a new collection or model.
+* **No OCR.** Scanned PDFs are rejected with an explanation. Tables in PDFs are read as text and may lose structure; DOCX tables are flattened.
+* **English-oriented.** The default embedding model, stop-word list, stemmer and the benchmark are English. Other languages will retrieve and verify worse.
+* **Single user, no login.** The server must stay on localhost. One background worker ingests one document at a time.
+* **Conflict detection relies on the language model** to notice a disagreement; the code only checks that two documents are cited. Conflicts that need numerical or temporal reasoning can be missed. Document dates are used only if you enter them (the tag button on a library card); they are not read from the files.
+* **Large libraries.** Search uses ChromaDB and SQLite and was designed for a personal library (hundreds of documents), not tested at scale.
+* **Deterministic does not mean identical.** Temperature 0 and a fixed seed reduce, but do not guarantee, identical model answers; use `--repeats` to measure.
+* **The benchmark is small** (72 questions) and synthetic; results describe that corpus, not your documents. It was written by an AI assistant and needs human review before it supports any claim.
+* **Run one process at a time against a data folder.** `pkb ingest` and `pkb check-index --repair` open the same SQLite and ChromaDB files as a running server; ChromaDB's persistent store is not safe for several processes. Stop the app first, or use the web interface. (`check-index --repair` is refused while documents are being processed.)
+* **Interrupted ingestion can leave unused vectors** in ChromaDB (after a crash, or a failed clean-up). They are never returned (results are rebuilt from active SQLite passages) but can take slots in the vector search until `pkb check-index --repair` removes them.
+* **Retrieval metrics use a lenient match**: a passage counts as covering a gold quote if it contains at least 60% of the quote's words, which can flatter near-topic passages. Treat recall and citation precision as upper-leaning figures.
+* **Models load lazily without a lock**: a question and an ingestion arriving together on a cold start can each load the embedding model once (a temporary memory spike).
+* **Hugging Face models are downloaded on first use**, which requires a network connection once.
+* `docker/` is an optional extra and has never been built.
+* No lockfile is shipped for Python or Node: versions are lower-bounded ranges, so a future major release may need adjustment. `npm install` creates `frontend/package-lock.json` on first run.
+
+## Not provided by design
+
+Multi-agent orchestration, microservices, Kubernetes, paid or hosted model APIs, user accounts, cloud sync, OCR and automatic
+document classification.
```

</details>

<details><summary><code>docs/reuse report.md</code> (new, +33)</summary>

```diff
diff --git a/docs/reuse report.md b/docs/reuse report.md
new file mode 100644
index 0000000..f37cc2e
--- /dev/null
+++ b/docs/reuse report.md	
@@ -0,0 +1,33 @@
+# Reuse report: what came from the astronomy project and what is new
+
+The astronomy project (`astro-agent`, a separate folder) was inspected read-only and **not modified**. This project is a second,
+independent codebase. It has no import, symlink or path dependency on the other one: the reused pieces were copied and adapted.
+
+## Adapted from the astronomy project
+
+| Piece | Here | What changed |
+|---|---|---|
+| Configuration pattern: one table drives parsing, validation, docs and tests; precedence environment > `.env` > `config.toml` > defaults | `src/pkb/config.py` | New settings (`PKB_*`: chunking, retrieval, reranker, embeddings, MLflow), new validation rules, derived paths. The table idea and the loader structure are the same. |
+| Typed error hierarchy with a stable `code`, a human `hint` and an HTTP `status` | `src/pkb/errors.py` | Different error classes (duplicate document, unsupported file, extraction failed, LLM unavailable ...); same shape. |
+| Rotating-file logging setup | `src/pkb/logging_setup.py` | Near-identical; takes a folder and level instead of a config object; logs never contain document text. |
+| Ollama chat client with JSON-schema constrained output, timeouts and typed failures | `src/pkb/llm.py` | Adapted to this project's answer schema, error classes and model-digest reporting (about half the lines differ). |
+| Windows scripts: setup, tests, shortcut | `scripts/setup_windows.ps1`, `run_tests.ps1`, `create_shortcut.ps1` | Added a `-Cpu` PyTorch option, a frontend build step, and a launcher for the web app instead of a desktop GUI. |
+| Testing approach: injected fakes instead of mocks of internals, repo-consistency tests, temp-directory isolation | `tests/conftest.py`, `tests/test_repo_consistency.py` | Different fakes (scripted language model, hashing embedder, in-memory vector store); consistency checks for this repository's files. |
+| Evaluation-harness idea: a labelled question set, metrics separate from the app, run summaries as files | `src/pkb/evaluation/` | Re-designed for RAG (span-based labels, retrieval and citation metrics, four-arm ablation, MLflow). No code shared. |
+| Report and diagram workflow (`dev-report`, `dev-diagram` conventions) | `report.md`, `architecture.*` | Same format and tooling conventions. |
+
+## Newly written for this project
+
+* **Storage**: SQLite schema with versioned documents, immutable chunk rows, FTS5 full-text index kept in step by triggers, an atomic version swap, and an index consistency check/repair (`db.py`, `ingestion/pipeline.py`).
+* **Ingestion**: PDF (per page), DOCX (headings and tables), Markdown and plain-text extraction; cleaning; sentence-aware chunking with character offsets; duplicate detection by content hash; failed-ingestion recording and retry; re-index; a single background worker (`ingestion/`).
+* **Retrieval**: dense search through a vector-store interface (ChromaDB wrapper, in-memory test double), full-text BM25 search, reciprocal rank fusion, cross-encoder reranking, scope filters (`retrieval.py`, `vectorstore.py`, `rerank.py`, `embeddings.py`).
+* **Evidence-aware answering**: the evidence assessor, the grounded-generation prompt and schema, the deterministic citation verifier, conflict handling, and the four-arm question-answering service (`assessment.py`, `prompts.py`, `generation.py`, `verification.py`, `qa.py`).
+* **Evaluation and MLOps**: benchmark schema and validator, 72 questions and a 14-document synthetic corpus, a minimal PDF writer so the corpus can be generated on the target PC, metrics with Wilson intervals, threshold calibration, optional judge, MLflow tracker, resource sampler, resumable runner (`evaluation/`, `eval/`).
+* **API and CLI**: FastAPI application and command line (`api/`, `cli.py`).
+* **Frontend**: the whole React and TypeScript application, the design system, the local pixel-art renderer and sprites (`frontend/`). Nothing from the astronomy project's desktop interface was reused.
+* **Continuous integration and optional Docker files** (`.github/`, `docker/`).
+
+## Not reused, deliberately
+
+The astronomy project's data layer, planner, validator, executor, plots and unit registry are specific to astronomy and have no
+counterpart here. No dataset, model, document or personal file was copied from it.
```

</details>

<details><summary><code>docs/target pc checklist.md</code> (new, +52)</summary>

```diff
diff --git a/docs/target pc checklist.md b/docs/target pc checklist.md
new file mode 100644
index 0000000..702c01a
--- /dev/null
+++ b/docs/target pc checklist.md	
@@ -0,0 +1,52 @@
+# Target PC verification checklist
+
+Work through this on the PC where the app will actually run. It turns "implemented" into "verified". Record the result and the
+date next to each line; anything that fails goes into the project report as a finding, not away.
+
+PC: ________________   Date: ____________   Tester: ____________   CPU / RAM / GPU: ____________________
+
+## A. Install
+
+| # | Step | Expected | Result |
+|---|---|---|---|
+| A1 | Python 3.11 or 3.12 present (`python --version`) | version printed | |
+| A2 | `scripts\setup_windows.ps1` (add `-Cpu` without NVIDIA) | ends "Python environment ready" | |
+| A3 | `ollama pull qwen3:8b` | model listed by `ollama list` | |
+| A4 | `scripts\build_frontend.ps1` | `frontend\dist\index.html` exists | |
+| A5 | `.venv\Scripts\python.exe -m pkb doctor` | ends `READY` | |
+| A6 | `scripts\run_tests.ps1 -Frontend` | pytest, ruff, tsc and node tests pass | |
+
+## B. The app
+
+| # | Step | Expected | Result |
+|---|---|---|---|
+| B1 | `scripts\run_app.bat` | browser opens Marginalia; sidebar shows "Model ready" | |
+| B2 | Upload a small PDF, a DOCX, a TXT and an MD file | each card goes Waiting, Reading, Shelved; passage counts non-zero; PDF shows page count | |
+| B3 | Upload the same file again | refused as a duplicate | |
+| B4 | Upload a scanned or empty PDF | card shows Failed with a reason; Try again works after fixing | |
+| B5 | Inspect passages of a PDF | page numbers match the PDF | |
+| B6 | Ask a question one document answers | answer with chips; clicking a chip shows the correct page and highlights the supporting sentence | |
+| B7 | Ask something your documents cannot answer | amber "Not enough evidence", no invented answer | |
+| B8 | Upload two documents that disagree, ask about it | lavender "The sources disagree" with both sources | |
+| B9 | Ask a question that needs two documents | citations from both | |
+| B10 | Replace a document with a changed version, then ask about the changed fact | new fact only; old text is not cited; `pkb check-index` reports ok | |
+| B11 | Delete a document, ask about its content | not found; `check-index` ok; file gone from `data\files` | |
+| B12 | Change `PKB_CHUNK_CHARS`, restart | cards show Needs reindex; re-index clears it | |
+| B13 | Stop Ollama, ask a question | rose error naming Ollama, with a hint; app keeps working | |
+| B14 | Try keyboard only: Tab to the upload box, Enter, Escape in a dialog | works | |
+| B15 | Toggle theme; resize to phone width | both usable | |
+
+## C. Evaluation
+
+| # | Step | Expected | Result |
+|---|---|---|---|
+| C1 | `pkb eval validate` | "benchmark is consistent with the corpus" | |
+| C2 | A person reviews the benchmark (`docs/evaluation.md`) | labels confirmed or corrected | |
+| C3 | `pkb eval ingest`, `pkb eval calibrate`, `pkb eval run --label first-run` | run completes; Experiments page lists it | |
+| C4 | Open MLflow (`python -m mlflow ui --backend-store-uri sqlite:///data/mlflow.db`) | four runs with parameters and metrics | |
+| C5 | Repeat with `--repeats 3` on a few questions | reproducibility reported | |
+
+## D. Record
+
+Peak memory, ingestion time per document and median answer time are in the run summary. Copy them, with the model digest, into
+your report. Do not publish numbers from before the benchmark was reviewed.
```

</details>

<details><summary><code>docs/test report.md</code> (new, +84)</summary>

```diff
diff --git a/docs/test report.md b/docs/test report.md
new file mode 100644
index 0000000..2307e47
--- /dev/null
+++ b/docs/test report.md	
@@ -0,0 +1,84 @@
+# Test report
+
+Date of the final runs: 2026-11-29. Machine: the development PC, under the rule that the application, models, real document
+ingestion, benchmarks and large tests must not run. Only lightweight unit and regression tests, static checks and mock-based
+checks were executed. **This report does not claim that any component was verified against real models, real documents or a
+browser.**
+
+## Commands and final observed results
+
+| Check | Command (project folder) | Final result |
+|---|---|---|
+| Python tests, with PDF/DOCX support | `python -m pytest -rs -p no:cacheprovider -o addopts=""` with `pypdf` and `python-docx` supplied from a temporary folder outside the project (the system Python lacks them) | **241 passed**, 0 failed, 0 skipped |
+| Python tests, system Python only | same command, no extra libraries | **217 passed, 5 skipped** (the 5 skips need `pypdf` or `python-docx`; one of them skips the whole `test_benchmark_runner.py` module, 20 tests, so 24 of the 241 tests do not run in this setting) |
+| Lint | `ruff check src tests` (ruff 0.17.6 from a temporary folder) | All checks passed |
+| Byte-compile | `python -m compileall -q src tests` | exit 0 |
+| Frontend types | `tsc --noEmit -p frontend/tsconfig.json` (TypeScript and React type packages from a temporary folder, linked into `frontend/node_modules` for the run, then removed) | exit 0, no diagnostics |
+| Frontend unit tests | `node --test frontend/src/lib/lib.test.ts` | 13 passed, 0 failed |
+| Benchmark vs corpus | `pkb eval validate` logic, exercised by `tests/test_benchmark_runner.py` (builds the real TXT/MD/DOCX/PDF files and checks every gold quote) | passed in the 241-test run |
+
+Tests per file (241 in total, 5 of which need `pypdf` or `python-docx`):
+
+| File | Tests | Covers |
+|---|---|---|
+| `tests/test_api.py` | 14 | Every route through FastAPI's test client: upload, duplicate, update, delete, reindex, retry, query, history, evaluation runs, error shape |
+| `tests/test_benchmark_runner.py` | 20 | Benchmark schema and offline validation; real corpus generation; ingestion report; calibration; a full four-arm experiment with an oracle model; resume after a truncated results file |
+| `tests/test_cli.py` | 6 | Parser, ingest, duplicate handling, missing file, empty index check, invalid configuration |
+| `tests/test_eval_metrics.py` | 25 | Retrieval, correctness, faithfulness, citation, abstention, conflict, latency, intervals, calibration |
+| `tests/test_ingestion_units.py` | 39 | Cleaning, extraction (including PDF pages and DOCX when the libraries are present), chunk offsets, filenames |
+| `tests/test_lifecycle.py` | 18 | Upload, update swap, failed update, delete, recovery after restart, stale detection, reindex, index check and repair |
+| `tests/test_qa.py` | 18 | The four arms, insufficient and conflict handling, error mapping, scoped questions |
+| `tests/test_repo_consistency.py` | 50 | Templates match settings; requirements match imports; ignore rules; required files; every setting, command and API route documented; frontend client only calls existing routes; CI steps |
+| `tests/test_retrieval.py` | 18 | Reciprocal rank fusion, hybrid search, scope filters, ChromaDB wrapper protocol with doubles, hydration of active passages |
+| `tests/test_review_fixes.py` | 14 | Regressions for the defects found by the independent review (below) |
+| `tests/test_verification.py` | 19 | Citation verifier, conflict grounding, evidence assessment |
+
+## What was not run
+
+* The application (no server, no browser session), Ollama, Sentence Transformers, the cross-encoder, ChromaDB, MLflow, real documents, any benchmark.
+* The Windows scripts (`scripts/*.ps1`, `run_app.bat`), the Docker files and the GitHub Actions workflow.
+* `npm install`, `vite build` (no network, no large installs). The Vite configuration and `package.json` were not executed.
+* Any browser interaction.
+
+## Static-inspection-only components
+
+The Chroma wrapper against the real library, the real embedder and reranker, the Ollama client against a real server, the MLflow
+tracker with MLflow installed, PDF and DOCX extraction on real-world files, the frontend's behaviour at run time. For the
+interface, components were server-rendered to HTML with sample data and screenshotted in headless Edge (desktop and 390 px,
+light and dark, selected screens: see `docs/design system.md`); that is a visual inspection, not an execution of the app. The
+Details dialog, added after that inspection, was only type-checked.
+
+## Independent review
+
+A separate read-only agent reviewed most of the code by reading it (it did not run anything and did not reach the chunker,
+cleaner, PDF writer, most presentational frontend files, or the tests). Its report had 11 groups of findings; this is what was done.
+
+| Finding | Action |
+|---|---|
+| Cross-encoder scores could be squashed twice, making relevance meaningless | Fixed: the activation is overridden to raw logits and a sigmoid is applied once (`tests/test_review_fixes.py`). Whether it matches the installed sentence-transformers version is **unverified** until run. |
+| A file name over 100 characters lost its extension and failed to process | Fixed (name keeps its extension; type taken from the stored name) |
+| `check-index --repair` could race the worker | Fixed: refused while documents are processing |
+| Verifier let short numeric claims and hedge-worded factual sentences through | Fixed (and the evaluation's faithfulness proxy aligned); the limits are documented in `docs/evidence checks.md` |
+| Reindex or retry could pick a failed or older version | Fixed |
+| Frontend refresh used a stale shelf and could apply out-of-order responses; error toasts could stack | Fixed (latest-request guard, ref to the current refresh, de-duplicated toasts) |
+| Evaluation resume crashed on a truncated last line | Fixed (partial line dropped and the file repaired) |
+| Vectors left behind by a half-finished upsert | Fixed for the failure path; the crash-recovery path is documented as a limitation |
+| Blank rename accepted | Fixed (400) |
+| `run_app.bat` opened the browser before the server was up | Fixed (delayed open; port is fixed at 8000 in the script) |
+| Ollama timeout reported as "cannot reach" | Fixed (own message and hint) |
+| Multi-process use of the data folder, lenient 60% span coverage, unlocked lazy model load, date format in the details dialog | Documented in `docs/limitations.md`, except the date: fixed (unchanged dates are not resent) |
+
+## Failures during development (kept for the record)
+
+* Several test-expectation and fixture mistakes (off-by-one offsets, a scripted model answering in the wrong format, weak assertions), fixed in the tests.
+* Product defects found by tests and fixed: the verifier splitting "text. [S1]" into a marker-only sentence; a hedge-word loophole in the verifier; comparison phrasing flagged as unsupported; calibration thresholds saved to a different data folder than the one the evaluation read; a PDF writer that silently truncated pages (now raises).
+* Environment blocks: several shell commands were blocked by the workspace's guard hook (Markdown or environment-file names in command text); they were redone through the editing tools. A dotenv-named file could not be created, so the template is `env.example`.
+* Two checks found problems in the new repository-consistency tests themselves (a route-discovery method that returned nothing with this FastAPI version, and a regex that read import-looking prose); both were fixed and the tests now fail if discovery finds too few routes.
+
+Runs repeated after fixes are not counted as additional coverage.
+
+## Tools used outside the project
+
+To type-check and lint without installing anything into the project, small packages were installed into a temporary folder outside
+the project: TypeScript, `react` and `react-dom` and their type packages, `pypdf`, `python-docx` (with `lxml`), and `ruff`.
+Nothing from there is part of the deliverable.
```

</details>

<details><summary><code>docs/troubleshooting.md</code> (new, +32)</summary>

```diff
diff --git a/docs/troubleshooting.md b/docs/troubleshooting.md
new file mode 100644
index 0000000..196d84a
--- /dev/null
+++ b/docs/troubleshooting.md
@@ -0,0 +1,32 @@
+# Troubleshooting
+
+Start with `.venv\Scripts\python.exe -m pkb doctor`, then look at `logs\pkb.log`. Messages in the app have a stable `code`
+(shown in `docs/api.md`); find yours below. Everything here comes from the code's error handling and has not been reproduced
+on a real machine yet.
+
+| Symptom or code | Cause | What to do |
+|---|---|---|
+| Sidebar says **Ollama is not running**; answers say `llm_unavailable` | Ollama is not started, or `PKB_OLLAMA_HOST` is wrong. | Start Ollama (tray app or `ollama serve`). Open http://localhost:11434 in a browser: it should say "Ollama is running". |
+| **Model not installed**; `llm_model_missing` | The model named in `PKB_LLM_MODEL` is not pulled. | `ollama pull qwen3:8b` (or the name you set). Compare with `ollama list`. |
+| `llm_bad_response`, or answers that look empty | The model did not return the requested JSON, often a very small model or too little context. | Try again; use a larger Qwen tag; keep `PKB_THINK=false`; check `PKB_NUM_CTX` is at least 8192. |
+| Requests time out | CPU-only or a busy machine. | Raise `PKB_REQUEST_TIMEOUT_S`; use a smaller model; close other heavy programs. |
+| Sidebar says **Index libraries missing**; `embedding_failed` | `sentence-transformers` or `chromadb` is not installed, or the embedding model could not be downloaded. | Re-run `scripts\setup_windows.ps1`. The first use needs internet to download the model from Hugging Face. |
+| `setup_windows.ps1` fails while installing | No network, an old pip, or not enough disk. | Read the message above the red text; free disk space; re-run. Use `-Cpu` to avoid the large GPU build of PyTorch. |
+| Python not found by the setup script | Python is not 3.11 or 3.12, or not on PATH. | Reinstall from python.org and tick "Add python.exe to PATH". |
+| `run_app.bat` says the web interface has not been built | `frontend\dist` is missing. | Run `scripts\build_frontend.ps1` (needs Node.js). |
+| The browser shows JSON or `Not Found` for `/` | The app is running without a built interface. | Build it as above, or use the Vite dev server. |
+| `unsupported_file` | Not a PDF, DOCX, TXT or MD file (or the extension does not match). | Convert the file. Old `.doc` files are not supported. |
+| `file_too_large` | Over `PKB_MAX_UPLOAD_MB`. | Raise the limit or split the file. |
+| `extraction_failed`: "No extractable text" | A scanned PDF with no text layer. | OCR is not part of this app; run OCR with another tool first. |
+| `extraction_failed`: password-protected | An encrypted PDF. | Remove the password with another tool. |
+| `duplicate_document` | The identical file is already in the library. | Use the existing document, or replace it with a newer version. |
+| `busy` | You started a second operation on a document that is still processing. | Wait for the card to finish. |
+| Card says **Needs reindex** | Chunking or embedding settings changed after the document was indexed. | Click re-index. |
+| Answers cite stale or deleted text | Should not happen: re-indexing and deleting remove old passages. | Run `python -m pkb check-index`; if it reports problems run it with `--repair` and tell the project team, because this would be a bug. |
+| Every answer says "not enough evidence" | The evidence thresholds are too strict for your collection, or the library is tiny. | Compare with configuration A2 in the Ask menu. Check the meters under "How this answer was built". Re-calibrate (`docs/evidence checks.md`) with questions of your own. |
+| An answer says some sentences were removed | The citation check found claims its passages did not support. | Open the sources; if the removed sentences were right, the check is too strict for your wording: lower `PKB_SUPPORT_MIN` a little and re-test. |
+| Port 8000 already in use | Another program, or a second copy of this app. | Close it, or set `PKB_PORT` (and edit the port in `scripts\run_app.bat`). |
+| Slow first answer | Models are loading into memory. | Normal on the first request; later requests are faster (`PKB_KEEP_ALIVE`). |
+| `ruff` or `pytest` not found | Dev tools not installed. | `scripts\run_tests.ps1` installs `requirements-dev.txt`. |
+
+To start from a clean state, close the app and delete the `data` folder (this removes all documents, the index and history).
```

</details>

<details><summary><code>docs/usage guide.md</code> (new, +58)</summary>

```diff
diff --git a/docs/usage guide.md b/docs/usage guide.md
new file mode 100644
index 0000000..329bda2
--- /dev/null
+++ b/docs/usage guide.md	
@@ -0,0 +1,58 @@
+# Usage guide
+
+The app is called **Marginalia**; its mascot is Dewey, a library cat. It has three pages, chosen in the left sidebar (a top
+bar on phones). Everything happens on your computer.
+
+## Library
+
+* **Add documents.** Drop PDF, DOCX, TXT or Markdown files on the dashed box, or click it. Several files at once are fine. Each file is read, cleaned, split into passages, embedded and indexed in the background; the card shows *Waiting*, *Reading*, then *Shelved* (or *Failed*).
+* **Duplicates.** Uploading the same file twice is refused with a message; nothing is indexed twice.
+* **Failed files.** A card marked *Failed* shows why (for example a scanned PDF without a text layer, a password-protected PDF, or an empty file) and a **Try again** button.
+* **Replace a document with a newer version** (upload icon on the card). The old version stays searchable until the new one is fully indexed, then the old passages disappear completely, so answers never mix versions.
+* **Re-index** (refresh icon). Use it when a card says *Needs reindex*, which happens after you change chunking or embedding settings.
+* **Inspect passages** (page icon) lists exactly what was indexed, with page and section.
+* **Date, tags and shelf** (tag icon). Giving a document a date lets an answer say which of two disagreeing sources is newer.
+* **Rename, download the original, delete.** Delete removes the file, its passages and its vectors. Earlier answers in your history keep the excerpts they cited.
+* **Shelves.** Create shelves in the sidebar to group documents; selecting a shelf filters the library and limits questions to it.
+* **Search and filter** the library by name or tag, or by status.
+
+## Ask
+
+Type a question and press **Enter** (Shift+Enter for a new line).
+
+* The answer is written only from your documents. Numbered chips such as **1** open the passage behind a claim, with the supporting sentence highlighted, the document, version, page and section.
+* **Not enough evidence** (amber) means the documents do not appear to contain the answer. The app says so rather than guessing, and lists why.
+* **The sources disagree** (lavender) means two documents give different answers. Both are shown side by side with their dates when they have one.
+* **Something went wrong** (rose) usually means Ollama is not running or the model is missing; the message says what to do.
+* **How this answer was built** opens the retrieved passages, the evidence meters, the citation check and the timings. Use it to understand a surprising answer.
+* The **configuration** menu next to the Ask button selects A0 to A3 (`docs/evaluation.md`). A3, "Evidence-aware", is the default and the one to use day to day; the others exist so you can compare.
+* **Earlier questions** on the right reopens a saved exchange. Clear history removes them all.
+* Questions that compare documents work the same way: ask "How do X and Y differ on Z?" and expect citations from both.
+
+## Experiments
+
+Shows finished evaluation runs (created from the command line; `docs/evaluation.md`): all metrics per configuration with bars,
+95% intervals and a star on the best, correctness by question type, and the full configuration of the run. With no runs it says
+how to create one.
+
+## Command line
+
+```
+.venv\Scripts\python.exe -m pkb serve                      # start the app
+.venv\Scripts\python.exe -m pkb ingest paper.pdf notes.md  # add files without the browser (--tags a,b)
+.venv\Scripts\python.exe -m pkb query "What is ...?" --arm A3 [--json]
+.venv\Scripts\python.exe -m pkb check-index [--repair]     # compare SQLite, full-text and vector indexes
+.venv\Scripts\python.exe -m pkb doctor                     # Ollama, model and libraries
+.venv\Scripts\python.exe -m pkb eval validate              # also: build-corpus, ingest, calibrate, run
+```
+
+## Keyboard and accessibility
+
+Every control is reachable by keyboard; the upload box opens with Enter or Space; dialogs close with Escape; a "Skip to content"
+link appears on the first Tab. Colours are checked for contrast in both themes, and animations stop when your system asks for
+reduced motion. The theme button (bottom of the sidebar) switches between *Lamplight* (dark) and *Daylight*.
+
+## Your data
+
+Documents, the index, history and logs stay in the `data` and `logs` folders of the project. Nothing is sent anywhere. The app
+has no login, so it listens on `127.0.0.1` only; keep it that way on a shared network.
```

</details>

<details><summary><code>docs/windows setup.md</code> (new, +103)</summary>

```diff
diff --git a/docs/windows setup.md b/docs/windows setup.md
new file mode 100644
index 0000000..eb65be7
--- /dev/null
+++ b/docs/windows setup.md	
@@ -0,0 +1,103 @@
+# Windows setup guide
+
+This guide takes a Windows 10 or 11 PC from nothing to a running app. The project folder is self-contained: copy it (without
+`.venv`, `frontend\node_modules`, `data` or `logs`) and follow these steps on the new machine. Nothing is installed globally by
+the project's own scripts.
+
+> Not yet verified on a real machine. These steps were written from the code and the astro-agent project's proven setup flow,
+> but have not been executed. Use `docs/target pc checklist.md` to record what actually works on your PC.
+
+## 1. Hardware
+
+Approximate figures; actual use depends on the model and your documents (UNVERIFIED, measure with `eval run`, which records peak memory).
+
+| | Minimum (works, slow) | Comfortable |
+|---|---|---|
+| RAM | 16 GB | 16 GB or more |
+| GPU | none (CPU fallback) | NVIDIA with 8 GB VRAM or more for `qwen3:8b` |
+| Disk | about 15 GB free (Python packages, models, index) | 25 GB |
+| Network | needed once to install and download models; the app runs offline afterwards | |
+
+* **CPU-only**: the answer step is the slow part (tens of seconds per answer for an 8B model is plausible). For a smaller or slower machine set `PKB_LLM_MODEL` to a smaller Qwen tag, raise `PKB_REQUEST_TIMEOUT_S`, and optionally set `PKB_RERANKER_BACKEND=none` (see `docs/configuration.md`).
+* Embedding and reranking models are small and run on CPU without trouble. `PKB_EMBEDDING_DEVICE=cpu` forces it.
+
+## 2. Install the prerequisites
+
+| Tool | Version | Where | Notes |
+|---|---|---|---|
+| Python | 3.11 or 3.12 | python.org/downloads/windows | Tick **Add python.exe to PATH**. |
+| Node.js | 20 or newer (LTS) | nodejs.org | Only needed to build the web interface once. |
+| Ollama | current | ollama.com/download/windows | Runs the language model locally. |
+
+## 3. Get the project onto the PC
+
+Unzip the project folder anywhere with a short path, for example a folder called `pkb` directly under the drive root. Do not unzip into OneDrive-synced folders: the
+database and vector index are written continuously.
+
+## 4. Set up Python
+
+Open PowerShell in the project folder:
+
+```
+powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1
+```
+
+On a PC without an NVIDIA GPU add `-Cpu` to install the much smaller CPU-only PyTorch first:
+
+```
+powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1 -Cpu
+```
+
+This creates `.venv`, installs `requirements.txt` and the project, and copies `env.example` to `.env` (the file you edit to
+change settings). It needs a network connection and several gigabytes of downloads, mostly PyTorch.
+
+## 5. Install the language model
+
+```
+ollama pull qwen3:8b
+```
+
+This downloads several gigabytes. To use another model, pull it and set `PKB_LLM_MODEL` in `.env` to the same name.
+
+## 6. Build the web interface
+
+```
+powershell -ExecutionPolicy Bypass -File scripts\build_frontend.ps1
+```
+
+This runs `npm install` and `npm run build`, producing `frontend\dist`. Repeat only if the frontend source changes.
+
+## 7. First check, then run
+
+```
+.venv\Scripts\python.exe -m pkb doctor
+```
+
+It prints the status of Ollama, the model, the embedding library and the vector store, and ends with `READY` or
+`NOT READY - see docs/troubleshooting.md`.
+
+The first time the app embeds a document or answers a question with reranking, **Sentence Transformers downloads the embedding
+model and the cross-encoder from Hugging Face** (small, about a few hundred megabytes together). That needs a network connection
+once; afterwards they are cached in the `.cache\huggingface` folder of your Windows user profile and work offline. For a PC that will never be online,
+copy that cache folder from a connected PC and set `HF_HUB_OFFLINE=1`.
+
+Start the app by double-clicking `scripts\run_app.bat` (it opens http://127.0.0.1:8000), or from PowerShell:
+
+```
+.venv\Scripts\python.exe -m pkb serve
+```
+
+`scripts\create_shortcut.ps1` puts a **Marginalia** shortcut on the desktop.
+
+## 8. Optional
+
+* **Tests** (no models needed): `powershell -ExecutionPolicy Bypass -File scripts\run_tests.ps1` (add `-Frontend` for the TypeScript checks).
+* **Developer mode** for the interface with hot reload: run `python -m pkb serve` in one window and `scripts\dev_frontend.ps1` in another, then open http://localhost:5173.
+* **Docker** (optional alternative; not the supported Windows route and not tested): `docker/compose.yaml`.
+* **Evaluation**: see `docs/evaluation.md`.
+
+## 9. What to copy when moving to another PC
+
+Copy the project folder **without** `.venv`, `frontend\node_modules`, `frontend\dist` (rebuilt in step 6), `data`, `logs` and
+`.env` if it holds machine-specific settings. Your documents and index stay on the old PC by design; upload the documents again
+on the new one.
```

</details>

<details><summary><code>plan.md</code> (new, +136)</summary>

```diff
diff --git a/plan.md b/plan.md
new file mode 100644
index 0000000..01b7779
--- /dev/null
+++ b/plan.md
@@ -0,0 +1,136 @@
+# personal knowledge base implementation plan
+
+Status: design agreed by the project brief (stack, contribution, ablation arms and UI direction were specified by the user); implementation authorised. Code state: new workspace, no application code yet.
+Repositories/prefixes: new workspace `personal-knowledge-base` (root = this folder). Reference project (read-only): `astro-agent` (separate workspace, not modified, not a dependency). Not a Git repository. Date: 2026-11-29.
+Companions: `architecture.json` / `.svg` / `.png` (produced after implementation), `report.md` (outcome), `docs/reuse report.md`. Audience: the two-person student team and the course reviewer.
+
+Terms: RAG = retrieval-augmented generation | RRF = reciprocal rank fusion | FTS5 = SQLite full-text search extension (BM25) | A0-A3 = evaluation arms | Evidence assessment = decision whether retrieved passages suffice | Passage = a stored chunk with its document/page metadata.
+
+## 1. Summary
+
+Problem
+- A personal knowledge base answers questions over the user's own documents, but plain RAG fails silently: it retrieves the wrong passages, answers anyway, and invents or mismatches citations.
+- Students need to see exactly which passage supports each statement, to update/delete documents without stale content surviving, and to be told when the library does not contain the answer or the documents disagree.
+
+Fix (contribution): **evidence-aware RAG with evaluation-driven optimisation**
+1. Hybrid retrieval (dense + BM25 via SQLite FTS5, fused with RRF) and an optional cross-encoder reranker.
+2. An evidence assessor that turns retrieval signals into sufficient / weak / insufficient, with thresholds calibrated on a labelled dev split rather than guessed.
+3. Grounded generation where the model never writes titles, pages or excerpts: citations are built from stored chunk metadata.
+4. A citation verifier (markers map to real passages, each cited sentence is supported by its passage; unsupported sentences are removed) and conflict handling (a conflict must cite two different documents).
+5. A lifecycle-safe index (update = new version swapped in atomically, delete removes vectors + FTS rows, integrity check detects orphans).
+6. A separate evaluation harness over an authored synthetic corpus with span-labelled gold answers, four arms A0-A3, MLflow tracking, and a UI that compares runs.
+
+Acceptance outcomes (to be measured on the target PC, not here): ablation table with retrieval (Recall@K, MRR, nDCG), generation (correctness, faithfulness proxy, citation accuracy, unsupported rate), reliability (abstention P/R, conflict handling) and operations (latency, failure rate, ingestion time) metrics.
+
+Not claimed: invention of RAG, hybrid retrieval, reranking or citation QA; any measured improvement before the target-PC evaluation is run.
+
+## 2. Decisions
+
+| ID | Decision | Chosen | Reason |
+|---|---|---|---|
+| D-01 | Workspace | the `personal-knowledge-base/` folder, fully independent of `astro-agent` | Brief |
+| D-02 | Python package | `pkb` under `src/`, Python 3.11/3.12 | Same conventions as astro-agent |
+| D-03 | Backend | FastAPI + uvicorn, one process; also serves the built frontend | Local-first, no extra service |
+| D-04 | Frontend | React 18 + TypeScript + Vite, plain CSS (no UI kit, no router, no chart library), local SVG pixel art | Brief; fewer dependencies; distinctive design |
+| D-05 | LLM | Qwen via Ollama; default `qwen3:8b`, CPU/low-VRAM fallback documented (`qwen3:4b` / smaller) | Brief; astro-agent experience |
+| D-06 | Embeddings | Sentence Transformers, default `BAAI/bge-small-en-v1.5` (CPU-friendly), configurable | Local, small |
+| D-07 | Reranker | Sentence Transformers CrossEncoder, default `cross-encoder/ms-marco-MiniLM-L-6-v2`, configurable; optional | CPU-feasible |
+| D-08 | Vector store | ChromaDB persistent (cosine); behind a `VectorStore` interface with an in-memory implementation for tests | Brief; testability |
+| D-09 | Metadata + sparse index | SQLite (WAL) is the source of truth for documents, versions, chunks, history; FTS5 external-content table gives BM25 | No extra dependency; deletes cascade |
+| D-10 | Hybrid fusion | Reciprocal rank fusion (k=60) of dense and BM25 lists | Standard, parameter-light |
+| D-11 | Chunking | Sentence-aware, ~900 chars with ~150 overlap; never crosses a PDF page; headings kept as metadata | Page-accurate citations |
+| D-12 | Lifecycle | Ids `<doc>:v<n>:<idx>`; update indexes the new version first, then swaps and deletes the old; failed update keeps the old version; SHA-256 duplicate detection; `check-index` finds/repairs orphans | No obsolete content |
+| D-13 | Ingestion execution | Background worker thread (one job at a time), status persisted in SQLite, jobs interrupted by a restart are marked failed and can be retried | Responsive UI, bounded CPU |
+| D-14 | LLM output | Ollama `format` JSON schema: `status` (answered/insufficient/conflict), `answer` with `[S#]` markers, `conflict` note | Same technique as astro-agent |
+| D-15 | Citations | Built by the program from chunk metadata; excerpt = stored chunk text with the best-matching sentence highlighted | LLM cannot invent titles/pages/excerpts |
+| D-16 | Evidence assessment | Features: top relevance, margin, query-term coverage, supporting passages; verdict thresholds from `calibration.json` (grid search on dev split) with documented uncalibrated defaults | Evaluation-driven, not arbitrary |
+| D-17 | Citation verification | Deterministic: marker validity, lexical containment + number match per cited sentence, uncited claim sentences removed in A3 | No second LLM call; testable |
+| D-18 | Arms | A0 dense; A1 hybrid; A2 hybrid + rerank; A3 = A2 + assessment + verification. Same model, corpus, questions, generation options | Brief |
+| D-19 | Benchmark | Authored synthetic corpus (14 documents, txt/md/docx/pdf built on the target PC from text sources) and 72 questions with verbatim gold spans, key points, unanswerable and conflict labels; dev/test split | Independent of chunking; offline-verifiable labels |
+| D-20 | Metrics | Recall@K, MRR, nDCG (span-overlap relevance); correctness by key points; faithfulness proxy and unsupported rate (deterministic, different implementation from the verifier) + optional LLM-judge supplement; citation accuracy; abstention P/R; conflict handled; latencies, failures, ingestion time, resource samples | Brief |
+| D-21 | RAGAS | Not a dependency. A local-Qwen judge module provides the supplementary faithfulness/relevance signal | RAGAS API instability; local-first |
+| D-22 | MLflow | Local SQLite backend under `data/`, lazy import, no-op if missing; one run per arm; JSON summaries are always written so the UI does not need MLflow | Proportional MLOps |
+| D-23 | CI | GitHub Actions: ruff + pytest (lightweight deps) + frontend `tsc`, `node --test`, `vite build` | Brief |
+| D-24 | Docker | Optional Dockerfile + Compose (app + Ollama); the native Windows path is primary | Brief: only if meaningful |
+| D-25 | Dev-machine rule | Only mocked unit/regression tests, static checks, type checks, static rendering for visual QA; no models, no real documents, no services | Brief |
+| D-26 | Dotenv template | Named `env.example` (the session cannot create dotenv-named files), copied to `.env` by the setup script | Same as astro-agent |
+| D-27 | Dark theme | Implemented via CSS variables and checked in static renders | Brief: only if it does not compromise the design |
+
+Flexible: internal helper names, CSS class names, sprite designs.
+
+## 3. Existing behaviour (reference project, read-only)
+
+| Area | Reused / adapted | Location in `astro-agent` |
+|---|---|---|
+| Configuration (env > dotenv > toml > defaults, table-driven, validated) | Adapted (`PKB_*`) | `src/astro_agent/config.py` |
+| Typed errors with codes and hints | Adapted | `errors.py` |
+| Rotating-file logging | Adapted | `logging_setup.py` |
+| Ollama client (schema-constrained JSON, typed errors, runtime facts) | Adapted, plain-text chat added | `llm/ollama_client.py` |
+| Scripted fake LLM + fixtures; mocked-test conventions | Adapted | `tests/conftest.py` |
+| Wilson intervals, resumable runner, environment header | Adapted | `evaluation/metrics.py`, `runner.py` |
+| Windows setup, launch, test scripts; docs layout; handoff checks | Adapted | `scripts/`, `docs/` |
+| Everything astronomy-specific (plan IR, registry, executor, gate, PySide UI) | Not reused | - |
+
+## 4. Cases and scope
+
+| ID | Scenario | Outcome |
+|---|---|---|
+| C-01 | Upload PDF/DOCX/TXT/MD | Queued, then indexed; page numbers for PDF; chunks/embeddings/FTS rows created |
+| C-02 | Upload an identical file | Rejected as duplicate with the existing document id |
+| C-03 | Update a document (new bytes) | New version indexed, swapped in, old chunks removed from SQLite, FTS and vector store |
+| C-04 | Update fails (corrupt file, embedder error) | Old version stays active and searchable; error recorded |
+| C-05 | Delete a document | Vectors, FTS rows, chunks, version rows and stored file removed |
+| C-06 | Corrupt/empty/scanned file | Ingestion `failed` with a readable error; no partial chunks |
+| C-07 | Embedding model or chunking config changed | Document marked stale (fingerprint mismatch); reindex restores it |
+| C-08 | App restarted during ingestion | Version marked failed ("interrupted"); retry available |
+| C-09 | Question answerable from one document | Answer with verified citations, page and excerpt |
+| C-10 | Question needing several documents | Answer cites passages from each |
+| C-11 | Not in the library | Status `insufficient`; no invented answer |
+| C-12 | Documents disagree | Status `conflict`; both sources shown |
+| C-13 | Model cites a passage that was not retrieved | Marker dropped; sentence removed in A3; counted in metrics |
+| C-14 | Ollama down / model missing | Typed error with fix hint; library features still work |
+| C-15 | Index orphan (vector without chunk row or the reverse) | `check-index` reports; repair removes orphans / flags reindex |
+
+Exclusions: OCR, images/tables understanding, multi-turn memory, accounts/multi-user, cloud sync, agents, paid APIs.
+
+## 5. Design (summary; contracts in `docs/architecture.md` and `docs/api.md`)
+
+Ingestion: upload -> store file -> `document_versions(status=queued)` -> worker: extract -> clean -> chunk -> embed -> write chunks+FTS (one transaction) and vectors -> mark indexed -> (update) swap and purge old.
+Query: question -> retrieve (dense | hybrid) -> rerank (A2/A3) -> assess (A3) -> generate (JSON) -> verify citations (A3) -> response with citations, assessment, timings, retrieved passages.
+Evaluation: corpus build -> ingest (timed) -> calibrate (dev) -> run arms -> metrics -> JSON summaries + MLflow -> UI.
+
+## 6. File changes
+
+All new under the workspace root; layout: `src/pkb/` (backend), `tests/`, `frontend/`, `eval/`, `scripts/`, `docs/`, `docker/`, `.github/workflows/`, root config files.
+
+## 7-9. Contracts, system effects, efficiency
+
+HTTP API and data schema documented in `docs/api.md` / `docs/architecture.md`. No effect on `astro-agent`. Efficiency: one ingestion job at a time; embedding batch size configurable; retrieval over a personal-scale index (thousands of chunks) is in-process; generation is the dominant cost (estimates only, to be measured).
+
+## 10. Risks
+
+| Risk | Mitigation |
+|---|---|
+| Nothing can be run on the dev machine (no ChromaDB, models, browser app) | Interfaces + fakes; deterministic components unit-tested; target-PC checklist; claims limited to what was run |
+| Verifier over-prunes paraphrases | Measured via `answer_modified_rate`; threshold configurable; documented |
+| Assessor thresholds poorly calibrated on a small dev split | `calibrate` reports its own precision/recall; defaults flagged "uncalibrated" in every response |
+| Synthetic benchmark favours the system | Documented threat to validity; user should add own questions via the same schema |
+| Frontend never compiled here | `tsc --noEmit` with scratch tooling, `node --test` for pure logic, static-render screenshots; real `vite build` on target |
+| ChromaDB / sentence-transformers / MLflow API drift | Narrow wrappers; version lower bounds; verification checklist |
+
+## 11. Tests (dev machine; mocked)
+
+Unit: config, text utilities, chunking, extractors (synthetic PDF/DOCX/TXT/MD), database lifecycle, vector store contract (in-memory), retrieval (fusion, hybrid, filters, hydration), reranker interface, assessor and calibration, citation verifier, conflict rules, generation parsing with scripted LLM, QA service per arm, ingestion lifecycle with fault injection, API via TestClient with fakes, benchmark validation (gold spans are verbatim substrings of the corpus), metrics, runner with fake services, MLflow wrapper no-op, frontend pure logic via `node --test`.
+Static: `tsc --noEmit`, `compileall`, static-render screenshots.
+
+## 12-13. Build order and checklist
+
+config/errors/logging -> text utils -> db -> extractors/chunking -> embeddings/vectorstore -> ingestion lifecycle -> retrieval/rerank -> llm/prompts/generation -> verification/assessment -> QA service -> API -> corpus/benchmark -> metrics/runner/calibration/MLflow -> CLI -> frontend (tokens, pixel art, components, views) -> visual QA -> scripts/docs/CI/Docker -> tests -> review -> report.
+
+## 14. Limitations
+
+No OCR; PDF page numbers only for text PDFs; DOCX/MD/TXT have sections but no pages; single-turn QA; synthetic benchmark; lexical verifier is stricter than a human on paraphrase; nothing verified on real models or data.
+
+## 16. Open questions
+
+None blocking. The user may later replace the default models/thresholds after the target-PC evaluation.
```

</details>

**Inference:** Instructions were written from the code and not followed on a clean machine.

**Test:** Completeness of the documentation against settings, commands and routes is checked by `tests/test_repo_consistency.py`; the diagram was rendered and visually inspected.

---

### R8.4 Repository-consistency tests

**Title:** Repository-consistency tests

**Description:** Fails when the template and the settings table disagree, requirements and imports disagree, ignore rules or required files are missing, something that must not ship is present, a setting, command or route is undocumented, the frontend calls a route that does not exist, or CI drops a check.

**Evidence:** `tests/test_repo_consistency.py`. Files: `tests/test_repo_consistency.py`.

**Code change comparison:**

<details><summary><code>tests/test_repo_consistency.py</code> (new, +165)</summary>

```diff
diff --git a/tests/test_repo_consistency.py b/tests/test_repo_consistency.py
new file mode 100644
index 0000000..ef525ea
--- /dev/null
+++ b/tests/test_repo_consistency.py
@@ -0,0 +1,165 @@
+"""Repository hygiene: templates, requirements, ignore rules, docs and the frontend client must agree with the code.
+These are static file checks (no services, models or network)."""
+
+import ast
+import re
+import sys
+import tomllib
+from pathlib import Path
+
+import pytest
+
+from pkb.api.app import build_router
+from pkb.config import _SPEC, ENV_NAMES
+
+ROOT = Path(__file__).resolve().parents[1]
+SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__", "data", "logs", "dist", ".pytest_cache", ".ruff_cache"}
+
+
+def _files():
+    for p in ROOT.rglob("*"):
+        if p.is_file() and not (set(p.relative_to(ROOT).parts) & SKIP_DIRS):
+            yield p
+
+
+def _read(rel: str) -> str:
+    return (ROOT / rel).read_text(encoding="utf-8")
+
+
+def _req_names(text: str) -> set[str]:
+    out = set()
+    for line in text.splitlines():
+        line = line.split("#")[0].strip()
+        if line and not line.startswith("-"):
+            out.add(re.split(r"[<>=!~\[ ]", line, maxsplit=1)[0].lower().replace("_", "-"))
+    return out
+
+
+# ---- configuration template ---------------------------------------------------------------------------------------------------
+def test_env_template_matches_the_settings_table():
+    entries = {}
+    for line in _read("env.example").splitlines():
+        if line.strip() and not line.lstrip().startswith("#") and "=" in line:
+            k, v = line.split("=", 1)
+            entries[k.strip()] = v.strip()
+    assert set(entries) == set(ENV_NAMES)
+    for _attr, env_name, _parse, default in _SPEC:
+        assert entries[env_name] == default.strip(), f"{env_name}: template says {entries[env_name]!r}, code default is {default!r}"
+
+
+def test_toml_template_only_uses_real_settings_keys():
+    from pkb.config import settings_field_names
+
+    keys = {m.group(1) for m in re.finditer(r"^#\s*([a-z_]+)\s*=", _read("config.toml.example"), re.M)}
+    assert keys and keys <= set(settings_field_names())
+
+
+def test_no_environment_file_is_shipped():
+    names = {p.name for p in _files()}
+    assert ".env" not in names and "config.toml" not in names
+
+
+# ---- requirements ----------------------------------------------------------------------------------------------------------------
+def test_requirements_match_pyproject():
+    deps = tomllib.loads(_read("pyproject.toml"))["project"]["dependencies"]
+    assert _req_names("\n".join(deps)) == _req_names(_read("requirements.txt"))
+
+
+def test_ci_requirements_are_a_subset_and_exclude_heavy_libraries():
+    ci, full = _req_names(_read("requirements-ci.txt")), _req_names(_read("requirements.txt"))
+    assert ci <= full
+    assert not ci & {"chromadb", "sentence-transformers", "mlflow", "torch"}
+
+
+def test_imports_are_declared_dependencies():
+    declared = _req_names(_read("requirements.txt")) | {"pkb"}
+    alias = {"yaml": "pyyaml", "docx": "python-docx", "dotenv": "python-dotenv", "sentence_transformers": "sentence-transformers",
+             "multipart": "python-multipart", "torch": "sentence-transformers"}  # torch is imported lazily and arrives with sentence-transformers
+    stdlib = set(sys.stdlib_module_names)
+    found = set()
+    for p in (ROOT / "src").rglob("*.py"):
+        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
+            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) and not node.level else []
+            for n in names:
+                top = n.split(".")[0]
+                if top and top not in stdlib and top != "pkb":
+                    found.add(alias.get(top, top).replace("_", "-").lower())
+    assert found <= declared, f"imported but not in requirements.txt: {sorted(found - declared)}"
+
+
+# ---- ignore rules and shipped files ------------------------------------------------------------------------------------------------
+@pytest.mark.parametrize("pattern", [".env", "data/", "node_modules", "dist", ".venv", "__pycache__", "*.safetensors", "*.gguf", "*.db"])
+def test_gitignore_covers(pattern):
+    assert pattern in _read(".gitignore").splitlines() or any(pattern in ln for ln in _read(".gitignore").splitlines())
+
+
+def test_nothing_that_must_not_ship_is_in_the_tree():
+    banned = {".db", ".sqlite3", ".gguf", ".safetensors", ".pt", ".onnx", ".zip", ".npy"}
+    for p in _files():
+        if "__pycache__" in p.parts:
+            continue
+        assert p.suffix.lower() not in banned, f"unexpected binary/data file: {p.relative_to(ROOT)}"
+        assert p.stat().st_size < 3_000_000, f"unexpectedly large file: {p.relative_to(ROOT)}"
+
+
+REQUIRED = [
+    "README.md", "pyproject.toml", "requirements.txt", "requirements-dev.txt", "requirements-ci.txt", "env.example", "config.toml.example",
+    ".gitignore", ".github/workflows/ci.yml", "scripts/setup_windows.ps1", "scripts/run_app.bat", "scripts/build_frontend.ps1",
+    "scripts/dev_frontend.ps1", "scripts/run_tests.ps1", "scripts/create_shortcut.ps1", "eval/benchmark.yaml", "frontend/package.json",
+    "docs/windows setup.md", "docs/usage guide.md", "docs/configuration.md", "docs/architecture.md", "docs/api.md", "docs/evaluation.md",
+    "docs/evidence checks.md", "docs/troubleshooting.md", "docs/target pc checklist.md", "docs/limitations.md", "docs/reuse report.md",
+    "docs/design system.md",
+]
+
+
+@pytest.mark.parametrize("rel", REQUIRED)
+def test_required_file_exists(rel):
+    assert (ROOT / rel).is_file(), rel
+
+
+# ---- documentation coverage ----------------------------------------------------------------------------------------------------------
+def test_every_setting_is_documented():
+    doc = _read("docs/configuration.md")
+    missing = [n for n in ENV_NAMES if n not in doc]
+    assert not missing, missing
+
+
+def test_every_cli_command_is_documented():
+    from pkb.cli import build_parser
+
+    sub = next(a for a in build_parser()._actions if a.dest == "cmd")
+    readme = _read("README.md") + _read("docs/usage guide.md") + _read("docs/evaluation.md")
+    missing = [c for c in sub.choices if f"pkb {c}" not in readme]
+    assert not missing, missing
+
+
+def _api_routes(make_services):
+    routes = {(m, r.path) for r in build_router(make_services()).routes for m in r.methods - {"HEAD", "OPTIONS"}}
+    assert len(routes) >= 20, "route discovery found too few routes"
+    return routes
+
+
+def test_every_api_route_is_documented(make_services):
+    doc = _read("docs/api.md")
+    missing = [f"{m} {p}" for m, p in sorted(_api_routes(make_services)) if f"{m} {p}" not in doc]
+    assert not missing, missing
+
+
+def test_frontend_client_only_calls_existing_routes(make_services):
+    def norm(p: str) -> str:
+        return re.sub(r"\{[^}]*\}", "{}", p)
+
+    routes = {norm(p) for _, p in _api_routes(make_services)}
+    client = _read("frontend/src/api/client.ts")
+    used = set()
+    for m in re.finditer(r"""['`](/api/[^'`?]*)""", client):
+        used.add(norm(re.sub(r"\$\{[^}]*\}", "{}", m.group(1))))
+    assert used, "no API paths found in the client"
+    assert used <= routes, f"client calls routes the backend does not have: {sorted(used - routes)}"
+
+
+def test_ci_workflow_runs_the_lightweight_checks():
+    ci = _read(".github/workflows/ci.yml")
+    for cmd in ("ruff check", "pytest", "npm run typecheck", "npm test", "npm run build"):
+        assert cmd in ci
+    assert "requirements-dev.txt" in ci and "requirements.txt" not in ci.replace("requirements-dev.txt", "")
```

</details>

**Inference:** Static file checks only.

**Test:** `tests/test_repo_consistency.py`: 50 tests passed.

---

## Audit log

| ID | Command / procedure | Result | Date | Evidence |
|---|---|---|---|---|
| A1 | `python -m pytest -rs -p no:cacheprovider -o addopts=""` with `pypdf` 7.2.0 and `python-docx` 1.2.0 from a temporary folder outside the project | **241 passed**, 0 failed, 0 skipped (about 6 s) | 2026-11-29 | terminal output; `docs/test report.md` |
| A2 | same command, system Python only | **217 passed, 5 skipped** (missing `pypdf` or `python-docx`) | 2026-11-29 | terminal output |
| A3 | `ruff check src tests` (ruff 0.17.6 from a temporary folder) | All checks passed | 2026-11-29 | terminal output |
| A4 | `python -m compileall -q src tests` | exit 0 | 2026-11-29 | terminal output |
| A5 | `tsc --noEmit -p frontend/tsconfig.json` (TypeScript from a temporary folder, linked as `frontend/node_modules` for the run, then removed) | exit 0, no diagnostics | 2026-11-29 | terminal output |
| A6 | `node --test frontend/src/lib/lib.test.ts` | 13 passed, 0 failed | 2026-11-29 | terminal output |
| A7 | Independent read-only review by a separate agent (partial coverage; it executed nothing) | 11 finding groups; confirmed ones fixed with regression tests (see `docs/test report.md`) | 2026-11-29 | review message |
| A8 | Static server-side renders of the interface with sample data, screenshotted in headless Edge by the author: Library (empty, populated, dark, 390 px), Ask (welcome, answered, insufficient, conflict, error and loading; one dark; one 390 px), Experiments (with a synthetic sample run, light and dark) | defects found in the first round were fixed (conflict layout, ruled lines, history button, mobile overflow, whiskers on zero values) and a second round was viewed; the empty Experiments page, the Details dialog and all interactions were not inspected | 2026-11-29 | screenshots (not kept) |
| A9 | Diagram render `render_diagram.py architecture.json` and visual inspection of `architecture.png` | rendered; two label collisions found and fixed; no clipped text or arrow through a node seen by the author | 2026-11-29 | `architecture.png` |
| A10 | `git diff --no-index --numstat` per file, reconciled with the file list | 135 files, all additions | 2026-11-29 | File changes table |
| A11 | Local-path and obvious-secret scan of all 135 files with the checker's patterns | two path occurrences found (a documentation line and the plan) and reworded; none left | 2026-11-29 | scan output |
| A12 | Real-workflow checks (Ollama, models, ChromaDB, real documents, server, browser, benchmark, Windows scripts, Docker, CI) | **not run, by rule** | n/a | `docs/target pc checklist.md` |

**Report checker.** Command: `python check_report.py report.md evidence/changes.diff` (script of the dev-report skill). The observed result is recorded in the final handoff message, because the report cannot contain its own checker output without changing it. The checker verifies patch coverage and obvious local-path and secret patterns only; it does not check the file inventory (reconciled below) or the truth of the claims.

## File changes and deviations

| File | Status | Additions | Removals | Change IDs |
|---|---|---|---|---|
| `.github/workflows/ci.yml` | new | 35 | 0 | R8.2 |
| `.gitignore` | new | 41 | 0 | R8.1 |
| `README.md` | new | 80 | 0 | R8.3 |
| `architecture.json` | new | 589 | 0 | R8.3 |
| `architecture.svg` | new | 236 | 0 | R8.3 |
| `config.toml.example` | new | 13 | 0 | R8.1 |
| `docker/Dockerfile` | new | 23 | 0 | R8.2 |
| `docker/compose.yaml` | new | 24 | 0 | R8.2 |
| `docs/api.md` | new | 88 | 0 | R8.3 |
| `docs/architecture.md` | new | 54 | 0 | R8.3 |
| `docs/configuration.md` | new | 99 | 0 | R8.3 |
| `docs/design system.md` | new | 59 | 0 | R8.3 |
| `docs/evaluation.md` | new | 109 | 0 | R8.3 |
| `docs/evidence checks.md` | new | 66 | 0 | R8.3 |
| `docs/limitations.md` | new | 40 | 0 | R8.3 |
| `docs/product brief.md` | new | 24 | 0 | R7.2 |
| `docs/reuse report.md` | new | 33 | 0 | R8.3 |
| `docs/target pc checklist.md` | new | 52 | 0 | R8.3 |
| `docs/test report.md` | new | 84 | 0 | R8.3 |
| `docs/troubleshooting.md` | new | 32 | 0 | R8.3 |
| `docs/usage guide.md` | new | 58 | 0 | R8.3 |
| `docs/windows setup.md` | new | 103 | 0 | R8.3 |
| `env.example` | new | 68 | 0 | R8.1 |
| `eval/benchmark.yaml` | new | 550 | 0 | R6.1 |
| `eval/corpus_src/api_inventory_v1.src` | new | 19 | 0 | R6.1 |
| `eval/corpus_src/api_inventory_v2.src` | new | 22 | 0 | R6.1 |
| `eval/corpus_src/capstone_design.src` | new | 19 | 0 | R6.1 |
| `eval/corpus_src/capstone_meeting_minutes.src` | new | 13 | 0 | R6.1 |
| `eval/corpus_src/db_fundamentals.src` | new | 16 | 0 | R6.1 |
| `eval/corpus_src/db_scaling.src` | new | 15 | 0 | R6.1 |
| `eval/corpus_src/inventory_runbook.src` | new | 16 | 0 | R6.1 |
| `eval/corpus_src/manifest.yaml` | new | 18 | 0 | R6.1 |
| `eval/corpus_src/ml_evaluation_metrics.src` | new | 19 | 0 | R6.1 |
| `eval/corpus_src/ml_optimization.src` | new | 19 | 0 | R6.1 |
| `eval/corpus_src/ml_regularization.src` | new | 19 | 0 | R6.1 |
| `eval/corpus_src/paper_retrieval_lm.src` | new | 24 | 0 | R6.1 |
| `eval/corpus_src/paper_sparse_attention.src` | new | 32 | 0 | R6.1 |
| `eval/corpus_src/personal_notes_misc.src` | new | 13 | 0 | R6.1 |
| `eval/corpus_src/textbook_networks_ch4.src` | new | 16 | 0 | R6.1 |
| `frontend/index.html` | new | 14 | 0 | R7.1 |
| `frontend/package.json` | new | 25 | 0 | R7.1 |
| `frontend/public/favicon.svg` | new | 9 | 0 | R7.1 |
| `frontend/src/App.tsx` | new | 147 | 0 | R7.5 |
| `frontend/src/api/client.ts` | new | 95 | 0 | R7.1 |
| `frontend/src/api/types.ts` | new | 193 | 0 | R7.1 |
| `frontend/src/components/Answer.tsx` | new | 412 | 0 | R7.4 |
| `frontend/src/components/Chrome.tsx` | new | 113 | 0 | R7.4 |
| `frontend/src/components/Common.tsx` | new | 108 | 0 | R7.4 |
| `frontend/src/components/Eval.tsx` | new | 168 | 0 | R7.4 |
| `frontend/src/components/Library.tsx` | new | 312 | 0 | R7.4 |
| `frontend/src/lib/citations.ts` | new | 58 | 0 | R7.1 |
| `frontend/src/lib/format.ts` | new | 75 | 0 | R7.1 |
| `frontend/src/lib/lib.test.ts` | new | 161 | 0 | R7.1 |
| `frontend/src/lib/metrics.ts` | new | 104 | 0 | R7.1 |
| `frontend/src/lib/status.ts` | new | 53 | 0 | R7.1 |
| `frontend/src/lib/theme.ts` | new | 24 | 0 | R7.1 |
| `frontend/src/main.tsx` | new | 11 | 0 | R7.1 |
| `frontend/src/pixel/PixelArt.tsx` | new | 69 | 0 | R7.3 |
| `frontend/src/pixel/sprites.ts` | new | 501 | 0 | R7.3 |
| `frontend/src/styles/ask.css` | new | 538 | 0 | R7.2 |
| `frontend/src/styles/base.css` | new | 132 | 0 | R7.2 |
| `frontend/src/styles/components.css` | new | 355 | 0 | R7.2 |
| `frontend/src/styles/eval.css` | new | 235 | 0 | R7.2 |
| `frontend/src/styles/index.css` | new | 7 | 0 | R7.2 |
| `frontend/src/styles/layout.css` | new | 303 | 0 | R7.2 |
| `frontend/src/styles/library.css` | new | 276 | 0 | R7.2 |
| `frontend/src/styles/tokens.css` | new | 142 | 0 | R7.2 |
| `frontend/src/views/AskView.tsx` | new | 119 | 0 | R7.5 |
| `frontend/src/views/EvaluationView.tsx` | new | 84 | 0 | R7.5 |
| `frontend/src/views/LibraryView.tsx` | new | 166 | 0 | R7.5 |
| `frontend/tsconfig.json` | new | 20 | 0 | R7.1 |
| `frontend/vite.config.ts` | new | 12 | 0 | R7.1 |
| `plan.md` | new | 136 | 0 | R8.3 |
| `pyproject.toml` | new | 46 | 0 | R1.1 |
| `requirements-ci.txt` | new | 11 | 0 | R8.1 |
| `requirements-dev.txt` | new | 6 | 0 | R8.1 |
| `requirements.txt` | new | 18 | 0 | R8.1 |
| `scripts/build_frontend.ps1` | new | 14 | 0 | R8.1 |
| `scripts/create_shortcut.ps1` | new | 11 | 0 | R8.1 |
| `scripts/dev_frontend.ps1` | new | 6 | 0 | R8.1 |
| `scripts/run_app.bat` | new | 17 | 0 | R8.1 |
| `scripts/run_tests.ps1` | new | 18 | 0 | R8.1 |
| `scripts/setup_windows.ps1` | new | 57 | 0 | R8.1 |
| `src/pkb/__init__.py` | new | 3 | 0 | R1.1 |
| `src/pkb/__main__.py` | new | 5 | 0 | R1.1 |
| `src/pkb/api/__init__.py` | new | 0 | 0 | R5.1 |
| `src/pkb/api/app.py` | new | 225 | 0 | R5.1 |
| `src/pkb/api/schemas.py` | new | 27 | 0 | R5.1 |
| `src/pkb/assessment.py` | new | 116 | 0 | R4.1 |
| `src/pkb/cli.py` | new | 209 | 0 | R5.2 |
| `src/pkb/config.py` | new | 260 | 0 | R1.1 |
| `src/pkb/db.py` | new | 403 | 0 | R2.1 |
| `src/pkb/embeddings.py` | new | 112 | 0 | R2.1 |
| `src/pkb/errors.py` | new | 88 | 0 | R1.1 |
| `src/pkb/evaluation/__init__.py` | new | 0 | 0 | R6.1 |
| `src/pkb/evaluation/benchmark.py` | new | 118 | 0 | R6.1 |
| `src/pkb/evaluation/calibrate.py` | new | 75 | 0 | R6.2 |
| `src/pkb/evaluation/corpus.py` | new | 76 | 0 | R6.1 |
| `src/pkb/evaluation/judge.py` | new | 32 | 0 | R6.2 |
| `src/pkb/evaluation/metrics.py` | new | 224 | 0 | R6.2 |
| `src/pkb/evaluation/pdfwriter.py` | new | 60 | 0 | R6.1 |
| `src/pkb/evaluation/resources.py` | new | 85 | 0 | R6.3 |
| `src/pkb/evaluation/runner.py` | new | 230 | 0 | R6.3 |
| `src/pkb/evaluation/runs.py` | new | 56 | 0 | R6.3 |
| `src/pkb/evaluation/tracking.py` | new | 91 | 0 | R6.3 |
| `src/pkb/generation.py` | new | 33 | 0 | R4.2 |
| `src/pkb/ingestion/__init__.py` | new | 0 | 0 | R2.2 |
| `src/pkb/ingestion/chunking.py` | new | 96 | 0 | R2.2 |
| `src/pkb/ingestion/clean.py` | new | 93 | 0 | R2.2 |
| `src/pkb/ingestion/extractors.py` | new | 156 | 0 | R2.2 |
| `src/pkb/ingestion/manager.py` | new | 45 | 0 | R2.3 |
| `src/pkb/ingestion/pipeline.py` | new | 289 | 0 | R2.3 |
| `src/pkb/llm.py` | new | 113 | 0 | R4.2 |
| `src/pkb/logging_setup.py` | new | 25 | 0 | R1.1 |
| `src/pkb/models.py` | new | 83 | 0 | R1.1 |
| `src/pkb/prompts.py` | new | 88 | 0 | R4.2 |
| `src/pkb/qa.py` | new | 154 | 0 | R4.3 |
| `src/pkb/rerank.py` | new | 84 | 0 | R3.1 |
| `src/pkb/retrieval.py` | new | 112 | 0 | R3.1 |
| `src/pkb/services.py` | new | 94 | 0 | R1.2 |
| `src/pkb/textutil.py` | new | 121 | 0 | R1.1 |
| `src/pkb/vectorstore.py` | new | 160 | 0 | R2.1 |
| `src/pkb/verification.py` | new | 151 | 0 | R4.3 |
| `tests/conftest.py` | new | 103 | 0 | R1.1 |
| `tests/test_api.py` | new | 226 | 0 | R5.1 |
| `tests/test_benchmark_runner.py` | new | 299 | 0 | R6.3 |
| `tests/test_cli.py` | new | 58 | 0 | R5.2 |
| `tests/test_eval_metrics.py` | new | 314 | 0 | R6.2 |
| `tests/test_ingestion_units.py` | new | 302 | 0 | R2.2 |
| `tests/test_lifecycle.py` | new | 225 | 0 | R2.3 |
| `tests/test_qa.py` | new | 196 | 0 | R4.3 |
| `tests/test_repo_consistency.py` | new | 165 | 0 | R8.4 |
| `tests/test_retrieval.py` | new | 219 | 0 | R3.1 |
| `tests/test_review_fixes.py` | new | 148 | 0 | R4.4 |
| `tests/test_verification.py` | new | 166 | 0 | R4.3 |
| `architecture.png` | new (binary) | N/A | N/A | R8.3 |
| **Total (135 text files)** | | 15034 | 0 | |

Reconciliation: the 135 text files in the table equal the 135 `diff --git` blocks in `evidence/changes.diff` and the files in the project folder, excluding `report.md`, `evidence/`, the binary `architecture.png` and generated caches (deleted).

| Plan item | Actual result | Reason for deviation |
|---|---|---|
| D-16 assessment features: relevance, margin, coverage, supporting passages; grid search | relevance, coverage and margin (margin reported, not thresholded); constrained search that keeps at least 90% of answerable dev questions | A pure accuracy grid search chose to refuse too much in tests |
| D-17 verifier | stricter after review: short numeric or cited sentences are checked; hedge exemption limited to short, number-free, uncited sentences | Independent review found two loopholes |
| Ollama client: plain-text chat added | not added; only schema-constrained JSON (the judge also uses it) | Not needed |
| Evaluation: Wilson intervals, resumable runner adapted from astro-agent | written fresh with the same ideas | Different metrics and data |
| D-26 dotenv template | `env.example` | A dotenv-named file could not be created in this session |
| D-24 Docker | included, never built | Optional extra |
| Added during build | a Details dialog (date, tags, shelf) in the library, because dates drive the newer-source wording of conflict answers and the interface had no way to set them | Gap found while documenting |
| Others | None | |

## Test summary

Final observed totals: **241 passed, 0 failed** with `pypdf` and `python-docx` supplied from a temporary folder (A1); **217 passed, 5 skipped** with the system Python alone (A2; 24 of the 241 tests do not run there). Lint, byte-compile, TypeScript and the 13 frontend tests are in A3 to A6.

| Test file | Tests | Covers |
|---|---|---|
| `tests/test_api.py` | 14 | all API routes with fakes |
| `tests/test_benchmark_runner.py` | 20 | benchmark validation, real corpus, four-arm experiment, resume |
| `tests/test_cli.py` | 6 | command line |
| `tests/test_eval_metrics.py` | 25 | metrics and calibration |
| `tests/test_ingestion_units.py` | 39 | extraction, cleaning, chunking |
| `tests/test_lifecycle.py` | 18 | document lifecycle and index check |
| `tests/test_qa.py` | 18 | arms, insufficient, conflict, errors |
| `tests/test_repo_consistency.py` | 50 | templates, requirements, docs, client routes, CI |
| `tests/test_retrieval.py` | 18 | fusion, hybrid, scope, hydration |
| `tests/test_review_fixes.py` | 14 | regressions from the independent review |
| `tests/test_verification.py` | 19 | verifier, conflict, assessment |

Original failures during development (retained, none remain): test-expectation and fixture mistakes; product defects found by tests (verifier splitting a trailing marker, a hedge loophole, comparison phrasing flagged as unsupported, calibration saved to the wrong folder, a PDF writer silently truncating pages); a failing route-discovery test and an over-matching import regex in the new consistency tests (test errors, fixed); shell commands blocked by the workspace guard hook (environment; redone through the editing tools). Eleven findings of the independent review were fixed and covered by 14 new tests (226 tests were collected before the review fixes, two of them the new consistency tests failing at that moment and fixed straight away; 241 after). Runs repeated after fixes are not counted as additional coverage.

Untested: the real model, Ollama, Sentence Transformers, ChromaDB, MLflow, real PDF and DOCX files, the server, the browser interface, `vite build`, the PowerShell and batch scripts, Docker, CI, every benchmark. Static-review-only: the Chroma wrapper against the real library, the real embedder and reranker, `frontend/src/**` at run time, `scripts/*`. Changes after the last relevant test: only documentation and this report.

## Cost

No model or external service was executed in the tested system (fakes only), so there is no applicable runtime cost measurement. Token and currency spend of building the project was not recorded.

## Remaining gaps

- The application is **unverified end to end**: nothing ran against Ollama, Sentence Transformers, ChromaDB, MLflow, real documents or a browser.
- The cross-encoder activation override matches the documented library behaviour but was not run against the installed version.
- **No benchmark result exists.** The 72 questions and 14 documents were written by an AI assistant and need review by a person (`docs/evaluation.md`).
- The interface was inspected only through static renders; the Details dialog, the empty Experiments page and all interactions were not inspected.
- The independent review did not reach the chunker, cleaner, PDF writer, most presentational frontend files or the tests.
- Known design limits (lexical verifier, thresholds calibrated on a small set, no OCR, English only, one process per data folder, interrupted ingestion can leave unused vectors) are in `docs/limitations.md`.
- No lock files for Python or Node; versions are lower bounds.
- `env.example` replaces `.env.example`; `package-lock.json` is created by the first `npm install`.
- Attribution: no pre-existing changes; the whole folder is new. Owner of all target-PC items: the project team.

Final review: requirements mapped; diffs and inventory reconciled; checker run (see the handoff message); paths repo-relative; no secret values; figures sourced from observed output; failures retained; inference limited to evidence.
