"""Configuration: real env > .env > config.toml > defaults. One table drives parsing, validation, docs and tests.
(Pattern adapted from the astro-agent project; all variables use the PKB_ prefix.)"""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Any, Mapping

from pkb.errors import ConfigError

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _bool(v: str) -> bool:
    s = str(v).strip().lower()
    if s in ("1", "true", "yes", "on"):
        return True
    if s in ("0", "false", "no", "off"):
        return False
    raise ValueError(f"not a boolean: {v!r}")


def _think(v: str) -> bool | None:
    s = str(v).strip().lower()
    return None if s == "unset" else _bool(s)


def _csv(v: str) -> tuple[str, ...]:
    return tuple(p.strip() for p in str(v).split(",") if p.strip())


# attr, env name, parser, default (strings, as they would appear in an environment file)
_SPEC: list[tuple[str, str, Any, str]] = [
    # server
    ("host", "PKB_HOST", str, "127.0.0.1"),
    ("port", "PKB_PORT", int, "8000"),
    ("cors_origins", "PKB_CORS_ORIGINS", _csv, "http://localhost:5173,http://127.0.0.1:5173"),
    ("static_dir", "PKB_STATIC_DIR", str, "frontend/dist"),
    # paths
    ("data_dir", "PKB_DATA_DIR", str, "data"),
    ("log_dir", "PKB_LOG_DIR", str, "logs"),
    ("eval_dir", "PKB_EVAL_DIR", str, "eval"),
    ("log_level", "PKB_LOG_LEVEL", str, "INFO"),
    ("max_upload_mb", "PKB_MAX_UPLOAD_MB", int, "50"),
    # LLM (Ollama)
    ("ollama_host", "PKB_OLLAMA_HOST", str, "http://localhost:11434"),
    ("llm_model", "PKB_LLM_MODEL", str, "qwen3:8b"),
    ("think", "PKB_THINK", _think, "false"),
    ("keep_alive", "PKB_KEEP_ALIVE", str, "10m"),
    ("request_timeout_s", "PKB_REQUEST_TIMEOUT_S", float, "180"),
    ("temperature", "PKB_TEMPERATURE", float, "0.0"),
    ("top_p", "PKB_TOP_P", float, "0.9"),
    ("seed", "PKB_SEED", int, "42"),
    ("num_ctx", "PKB_NUM_CTX", int, "8192"),
    ("num_predict", "PKB_NUM_PREDICT", int, "1024"),
    # embeddings
    ("embedding_backend", "PKB_EMBEDDING_BACKEND", str, "sentence-transformers"),
    ("embedding_model", "PKB_EMBEDDING_MODEL", str, "BAAI/bge-small-en-v1.5"),
    ("embedding_device", "PKB_EMBEDDING_DEVICE", str, "auto"),
    ("embedding_batch_size", "PKB_EMBEDDING_BATCH_SIZE", int, "32"),
    ("embedding_query_prefix", "PKB_EMBEDDING_QUERY_PREFIX", str, "Represent this sentence for searching relevant passages: "),
    # reranker
    ("reranker_backend", "PKB_RERANKER_BACKEND", str, "cross-encoder"),
    ("reranker_model", "PKB_RERANKER_MODEL", str, "cross-encoder/ms-marco-MiniLM-L-6-v2"),
    ("reranker_device", "PKB_RERANKER_DEVICE", str, "auto"),
    ("rerank_top_n", "PKB_RERANK_TOP_N", int, "20"),
    # vector store
    ("vector_backend", "PKB_VECTOR_BACKEND", str, "chroma"),
    # chunking
    ("chunk_chars", "PKB_CHUNK_CHARS", int, "900"),
    ("chunk_overlap_chars", "PKB_CHUNK_OVERLAP_CHARS", int, "150"),
    ("min_chunk_chars", "PKB_MIN_CHUNK_CHARS", int, "120"),
    # retrieval
    ("dense_top_k", "PKB_DENSE_TOP_K", int, "20"),
    ("sparse_top_k", "PKB_SPARSE_TOP_K", int, "20"),
    ("rrf_k", "PKB_RRF_K", int, "60"),
    ("final_top_k", "PKB_FINAL_TOP_K", int, "6"),
    # answering
    ("arm", "PKB_ARM", str, "A3"),
    ("support_min", "PKB_SUPPORT_MIN", float, "0.6"),
    # MLOps
    ("mlflow_tracking_uri", "PKB_MLFLOW_TRACKING_URI", str, ""),
    ("mlflow_experiment", "PKB_MLFLOW_EXPERIMENT", str, "pkb-rag-evaluation"),
    ("eval_repeats", "PKB_EVAL_REPEATS", int, "1"),
]

ENV_NAMES = [s[1] for s in _SPEC]
ARMS = ("A0", "A1", "A2", "A3")


@dataclass(frozen=True)
class Settings:
    host: str
    port: int
    cors_origins: tuple[str, ...]
    static_dir: Path
    data_dir: Path
    log_dir: Path
    eval_dir: Path
    log_level: str
    max_upload_mb: int
    ollama_host: str
    llm_model: str
    think: bool | None
    keep_alive: str
    request_timeout_s: float
    temperature: float
    top_p: float
    seed: int
    num_ctx: int
    num_predict: int
    embedding_backend: str
    embedding_model: str
    embedding_device: str
    embedding_batch_size: int
    embedding_query_prefix: str
    reranker_backend: str
    reranker_model: str
    reranker_device: str
    rerank_top_n: int
    vector_backend: str
    chunk_chars: int
    chunk_overlap_chars: int
    min_chunk_chars: int
    dense_top_k: int
    sparse_top_k: int
    rrf_k: int
    final_top_k: int
    arm: str
    support_min: float
    mlflow_tracking_uri: str
    mlflow_experiment: str
    eval_repeats: int
    project_root: Path = PROJECT_ROOT

    # ---- derived paths ------------------------------------------------------------------------------------
    @property
    def db_path(self) -> Path:
        return self.data_dir / "pkb.db"

    @property
    def files_dir(self) -> Path:
        return self.data_dir / "files"

    @property
    def chroma_dir(self) -> Path:
        return self.data_dir / "chroma"

    @property
    def eval_runs_dir(self) -> Path:
        return self.data_dir / "eval_runs"

    @property
    def eval_corpus_dir(self) -> Path:
        return self.data_dir / "eval_corpus"

    @property
    def calibration_path(self) -> Path:
        return self.data_dir / "calibration.json"

    @property
    def mlflow_uri(self) -> str:
        return self.mlflow_tracking_uri or f"sqlite:///{(self.data_dir / 'mlflow.db').as_posix()}"

    def generation_options(self) -> dict[str, Any]:
        """Ollama `options`, recorded with every experiment."""
        return {"temperature": self.temperature, "top_p": self.top_p, "seed": self.seed,
                "num_ctx": self.num_ctx, "num_predict": self.num_predict}

    def processing_params(self) -> dict[str, Any]:
        """Everything that changes what an indexed document looks like (part of the document fingerprint)."""
        return {"chunk_chars": self.chunk_chars, "chunk_overlap_chars": self.chunk_overlap_chars,
                "min_chunk_chars": self.min_chunk_chars, "embedding_backend": self.embedding_backend,
                "embedding_model": self.embedding_model}


def _read_toml(path: Path | None) -> dict[str, Any]:
    if path is None or not path.is_file():
        return {}
    try:
        with path.open("rb") as fh:
            return tomllib.load(fh)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ConfigError(f"cannot read {path}: {exc}") from exc


def _read_dotenv(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}
    from dotenv import dotenv_values

    return {k: v for k, v in dotenv_values(path).items() if v is not None}


def load_settings(*, env: Mapping[str, str] | None = None, project_root: Path = PROJECT_ROOT,
                  toml_path: Path | None = None, use_dotenv: bool = True) -> Settings:
    """`env=None` uses os.environ. Tests pass env={...} and use_dotenv=False for isolation."""
    env_map: dict[str, str] = {}
    if use_dotenv:
        env_map.update(_read_dotenv(project_root / ".env"))
    env_map.update(os.environ if env is None else env)
    toml = _read_toml(toml_path if toml_path is not None else project_root / "config.toml")

    values: dict[str, Any] = {}
    for attr, env_name, parse, default in _SPEC:
        raw = env_map.get(env_name)
        if raw is None or str(raw).strip() == "":
            raw = toml.get(attr, default)
        try:
            values[attr] = parse(raw)
        except (ValueError, TypeError) as exc:
            raise ConfigError(f"invalid value for {env_name}: {raw!r} ({exc})") from exc

    for key in ("static_dir", "data_dir", "log_dir", "eval_dir"):
        p = Path(values[key])
        values[key] = p if p.is_absolute() else project_root / p
    prefix = values["embedding_query_prefix"]
    if prefix and not prefix[-1].isspace():  # .env / TOML values lose their trailing space: "...passages:" + query would be glued together
        values["embedding_query_prefix"] = prefix + " "
    for key in ("arm", "log_level"):
        values[key] = values[key].upper()
    for key in ("embedding_backend", "reranker_backend", "vector_backend"):
        values[key] = values[key].lower()
    cfg = Settings(project_root=project_root, **values)
    _check(cfg)
    return cfg


def _check(c: Settings) -> None:
    if c.arm not in ARMS:
        raise ConfigError(f"PKB_ARM must be one of {ARMS}, got {c.arm!r}")
    if c.embedding_backend not in ("sentence-transformers", "hashing"):
        raise ConfigError("PKB_EMBEDDING_BACKEND must be 'sentence-transformers' or 'hashing'")
    if c.reranker_backend not in ("cross-encoder", "none"):
        raise ConfigError("PKB_RERANKER_BACKEND must be 'cross-encoder' or 'none'")
    if c.vector_backend not in ("chroma", "memory"):
        raise ConfigError("PKB_VECTOR_BACKEND must be 'chroma' or 'memory'")
    if not 1 <= c.port <= 65535:
        raise ConfigError("PKB_PORT must be between 1 and 65535")
    if c.chunk_chars < 200 or c.chunk_overlap_chars < 0 or c.chunk_overlap_chars >= c.chunk_chars // 2:
        raise ConfigError("PKB_CHUNK_CHARS must be >= 200 and PKB_CHUNK_OVERLAP_CHARS < half of it")
    if c.min_chunk_chars < 1 or c.min_chunk_chars >= c.chunk_chars:
        raise ConfigError("PKB_MIN_CHUNK_CHARS must be positive and smaller than PKB_CHUNK_CHARS")
    for name in ("dense_top_k", "sparse_top_k", "rrf_k", "final_top_k", "rerank_top_n", "embedding_batch_size", "max_upload_mb"):
        if getattr(c, name) < 1:
            raise ConfigError(f"{name} must be >= 1")
    if c.final_top_k > c.rerank_top_n:
        raise ConfigError("PKB_FINAL_TOP_K cannot exceed PKB_RERANK_TOP_N")
    if not 0.0 < c.support_min <= 1.0:
        raise ConfigError("PKB_SUPPORT_MIN must be in (0, 1]")
    if c.num_ctx < 2048 or c.num_predict < 64:
        raise ConfigError("PKB_NUM_CTX must be >= 2048 and PKB_NUM_PREDICT >= 64")
    if c.request_timeout_s <= 0:
        raise ConfigError("PKB_REQUEST_TIMEOUT_S must be positive")
    if not c.ollama_host.startswith(("http://", "https://")):
        raise ConfigError("PKB_OLLAMA_HOST must start with http:// or https://")


def settings_field_names() -> list[str]:
    return [f.name for f in fields(Settings)]
