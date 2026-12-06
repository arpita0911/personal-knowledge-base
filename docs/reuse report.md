# Reuse report: what came from the astronomy project and what is new

The astronomy project (`astro-agent`, a separate folder) was inspected read-only and **not modified**. This project is a second,
independent codebase. It has no import, symlink or path dependency on the other one: the reused pieces were copied and adapted.

## Adapted from the astronomy project

| Piece | Here | What changed |
|---|---|---|
| Configuration pattern: one table drives parsing, validation, docs and tests; precedence environment > `.env` > `config.toml` > defaults | `src/pkb/config.py` | New settings (`PKB_*`: chunking, retrieval, reranker, embeddings, MLflow), new validation rules, derived paths. The table idea and the loader structure are the same. |
| Typed error hierarchy with a stable `code`, a human `hint` and an HTTP `status` | `src/pkb/errors.py` | Different error classes (duplicate document, unsupported file, extraction failed, LLM unavailable ...); same shape. |
| Rotating-file logging setup | `src/pkb/logging_setup.py` | Near-identical; takes a folder and level instead of a config object; logs never contain document text. |
| Ollama chat client with JSON-schema constrained output, timeouts and typed failures | `src/pkb/llm.py` | Adapted to this project's answer schema, error classes and model-digest reporting (about half the lines differ). |
| Windows scripts: setup, tests, shortcut | `scripts/setup_windows.ps1`, `run_tests.ps1`, `create_shortcut.ps1` | Added a `-Cpu` PyTorch option, a frontend build step, and a launcher for the web app instead of a desktop GUI. |
| Testing approach: injected fakes instead of mocks of internals, repo-consistency tests, temp-directory isolation | `tests/conftest.py`, `tests/test_repo_consistency.py` | Different fakes (scripted language model, hashing embedder, in-memory vector store); consistency checks for this repository's files. |
| Evaluation-harness idea: a labelled question set, metrics separate from the app, run summaries as files | `src/pkb/evaluation/` | Re-designed for RAG (span-based labels, retrieval and citation metrics, four-arm ablation, MLflow). No code shared. |
| Report and diagram workflow (`dev-report`, `dev-diagram` conventions) | `report.md`, `architecture.*` | Same format and tooling conventions. |

## Newly written for this project

* **Storage**: SQLite schema with versioned documents, immutable chunk rows, FTS5 full-text index kept in step by triggers, an atomic version swap, and an index consistency check/repair (`db.py`, `ingestion/pipeline.py`).
* **Ingestion**: PDF (per page), DOCX (headings and tables), Markdown and plain-text extraction; cleaning; sentence-aware chunking with character offsets; duplicate detection by content hash; failed-ingestion recording and retry; re-index; a single background worker (`ingestion/`).
* **Retrieval**: dense search through a vector-store interface (ChromaDB wrapper, in-memory test double), full-text BM25 search, reciprocal rank fusion, cross-encoder reranking, scope filters (`retrieval.py`, `vectorstore.py`, `rerank.py`, `embeddings.py`).
* **Evidence-aware answering**: the evidence assessor, the grounded-generation prompt and schema, the deterministic citation verifier, conflict handling, and the four-arm question-answering service (`assessment.py`, `prompts.py`, `generation.py`, `verification.py`, `qa.py`).
* **Evaluation and MLOps**: benchmark schema and validator, 72 questions and a 14-document synthetic corpus, a minimal PDF writer so the corpus can be generated on the target PC, metrics with Wilson intervals, threshold calibration, optional judge, MLflow tracker, resource sampler, resumable runner (`evaluation/`, `eval/`).
* **API and CLI**: FastAPI application and command line (`api/`, `cli.py`).
* **Frontend**: the whole React and TypeScript application, the design system, the local pixel-art renderer and sprites (`frontend/`). Nothing from the astronomy project's desktop interface was reused.
* **Continuous integration and optional Docker files** (`.github/`, `docker/`).

## Not reused, deliberately

The astronomy project's data layer, planner, validator, executor, plots and unit registry are specific to astronomy and have no
counterpart here. No dataset, model, document or personal file was copied from it.
