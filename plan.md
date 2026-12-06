# personal knowledge base implementation plan

Status: design agreed by the project brief (stack, contribution, ablation arms and UI direction were specified by the user); implementation authorised. Code state: new workspace, no application code yet.
Repositories/prefixes: new workspace `personal-knowledge-base` (root = this folder). Reference project (read-only): `astro-agent` (separate workspace, not modified, not a dependency). Not a Git repository. Date: 2026-11-29.
Companions: `architecture.json` / `.svg` / `.png` (produced after implementation), `report.md` (outcome), `docs/reuse report.md`. Audience: the two-person student team and the course reviewer.

Terms: RAG = retrieval-augmented generation | RRF = reciprocal rank fusion | FTS5 = SQLite full-text search extension (BM25) | A0-A3 = evaluation arms | Evidence assessment = decision whether retrieved passages suffice | Passage = a stored chunk with its document/page metadata.

## 1. Summary

Problem
- A personal knowledge base answers questions over the user's own documents, but plain RAG fails silently: it retrieves the wrong passages, answers anyway, and invents or mismatches citations.
- Students need to see exactly which passage supports each statement, to update/delete documents without stale content surviving, and to be told when the library does not contain the answer or the documents disagree.

Fix (contribution): **evidence-aware RAG with evaluation-driven optimisation**
1. Hybrid retrieval (dense + BM25 via SQLite FTS5, fused with RRF) and an optional cross-encoder reranker.
2. An evidence assessor that turns retrieval signals into sufficient / weak / insufficient, with thresholds calibrated on a labelled dev split rather than guessed.
3. Grounded generation where the model never writes titles, pages or excerpts: citations are built from stored chunk metadata.
4. A citation verifier (markers map to real passages, each cited sentence is supported by its passage; unsupported sentences are removed) and conflict handling (a conflict must cite two different documents).
5. A lifecycle-safe index (update = new version swapped in atomically, delete removes vectors + FTS rows, integrity check detects orphans).
6. A separate evaluation harness over an authored synthetic corpus with span-labelled gold answers, four arms A0-A3, MLflow tracking, and a UI that compares runs.

Acceptance outcomes (to be measured on the target PC, not here): ablation table with retrieval (Recall@K, MRR, nDCG), generation (correctness, faithfulness proxy, citation accuracy, unsupported rate), reliability (abstention P/R, conflict handling) and operations (latency, failure rate, ingestion time) metrics.

Not claimed: invention of RAG, hybrid retrieval, reranking or citation QA; any measured improvement before the target-PC evaluation is run.

## 2. Decisions

| ID | Decision | Chosen | Reason |
|---|---|---|---|
| D-01 | Workspace | the `personal-knowledge-base/` folder, fully independent of `astro-agent` | Brief |
| D-02 | Python package | `pkb` under `src/`, Python 3.11/3.12 | Same conventions as astro-agent |
| D-03 | Backend | FastAPI + uvicorn, one process; also serves the built frontend | Local-first, no extra service |
| D-04 | Frontend | React 18 + TypeScript + Vite, plain CSS (no UI kit, no router, no chart library), local SVG pixel art | Brief; fewer dependencies; distinctive design |
| D-05 | LLM | Qwen via Ollama; default `qwen3:8b`, CPU/low-VRAM fallback documented (`qwen3:4b` / smaller) | Brief; astro-agent experience |
| D-06 | Embeddings | Sentence Transformers, default `BAAI/bge-small-en-v1.5` (CPU-friendly), configurable | Local, small |
| D-07 | Reranker | Sentence Transformers CrossEncoder, default `cross-encoder/ms-marco-MiniLM-L-6-v2`, configurable; optional | CPU-feasible |
| D-08 | Vector store | ChromaDB persistent (cosine); behind a `VectorStore` interface with an in-memory implementation for tests | Brief; testability |
| D-09 | Metadata + sparse index | SQLite (WAL) is the source of truth for documents, versions, chunks, history; FTS5 external-content table gives BM25 | No extra dependency; deletes cascade |
| D-10 | Hybrid fusion | Reciprocal rank fusion (k=60) of dense and BM25 lists | Standard, parameter-light |
| D-11 | Chunking | Sentence-aware, ~900 chars with ~150 overlap; never crosses a PDF page; headings kept as metadata | Page-accurate citations |
| D-12 | Lifecycle | Ids `<doc>:v<n>:<idx>`; update indexes the new version first, then swaps and deletes the old; failed update keeps the old version; SHA-256 duplicate detection; `check-index` finds/repairs orphans | No obsolete content |
| D-13 | Ingestion execution | Background worker thread (one job at a time), status persisted in SQLite, jobs interrupted by a restart are marked failed and can be retried | Responsive UI, bounded CPU |
| D-14 | LLM output | Ollama `format` JSON schema: `status` (answered/insufficient/conflict), `answer` with `[S#]` markers, `conflict` note | Same technique as astro-agent |
| D-15 | Citations | Built by the program from chunk metadata; excerpt = stored chunk text with the best-matching sentence highlighted | LLM cannot invent titles/pages/excerpts |
| D-16 | Evidence assessment | Features: top relevance, margin, query-term coverage, supporting passages; verdict thresholds from `calibration.json` (grid search on dev split) with documented uncalibrated defaults | Evaluation-driven, not arbitrary |
| D-17 | Citation verification | Deterministic: marker validity, lexical containment + number match per cited sentence, uncited claim sentences removed in A3 | No second LLM call; testable |
| D-18 | Arms | A0 dense; A1 hybrid; A2 hybrid + rerank; A3 = A2 + assessment + verification. Same model, corpus, questions, generation options | Brief |
| D-19 | Benchmark | Authored synthetic corpus (14 documents, txt/md/docx/pdf built on the target PC from text sources) and 72 questions with verbatim gold spans, key points, unanswerable and conflict labels; dev/test split | Independent of chunking; offline-verifiable labels |
| D-20 | Metrics | Recall@K, MRR, nDCG (span-overlap relevance); correctness by key points; faithfulness proxy and unsupported rate (deterministic, different implementation from the verifier) + optional LLM-judge supplement; citation accuracy; abstention P/R; conflict handled; latencies, failures, ingestion time, resource samples | Brief |
| D-21 | RAGAS | Not a dependency. A local-Qwen judge module provides the supplementary faithfulness/relevance signal | RAGAS API instability; local-first |
| D-22 | MLflow | Local SQLite backend under `data/`, lazy import, no-op if missing; one run per arm; JSON summaries are always written so the UI does not need MLflow | Proportional MLOps |
| D-23 | CI | GitHub Actions: ruff + pytest (lightweight deps) + frontend `tsc`, `node --test`, `vite build` | Brief |
| D-24 | Docker | Optional Dockerfile + Compose (app + Ollama); the native Windows path is primary | Brief: only if meaningful |
| D-25 | Dev-machine rule | Only mocked unit/regression tests, static checks, type checks, static rendering for visual QA; no models, no real documents, no services | Brief |
| D-26 | Dotenv template | Named `env.example` (the session cannot create dotenv-named files), copied to `.env` by the setup script | Same as astro-agent |
| D-27 | Dark theme | Implemented via CSS variables and checked in static renders | Brief: only if it does not compromise the design |

Flexible: internal helper names, CSS class names, sprite designs.

## 3. Existing behaviour (reference project, read-only)

| Area | Reused / adapted | Location in `astro-agent` |
|---|---|---|
| Configuration (env > dotenv > toml > defaults, table-driven, validated) | Adapted (`PKB_*`) | `src/astro_agent/config.py` |
| Typed errors with codes and hints | Adapted | `errors.py` |
| Rotating-file logging | Adapted | `logging_setup.py` |
| Ollama client (schema-constrained JSON, typed errors, runtime facts) | Adapted, plain-text chat added | `llm/ollama_client.py` |
| Scripted fake LLM + fixtures; mocked-test conventions | Adapted | `tests/conftest.py` |
| Wilson intervals, resumable runner, environment header | Adapted | `evaluation/metrics.py`, `runner.py` |
| Windows setup, launch, test scripts; docs layout; handoff checks | Adapted | `scripts/`, `docs/` |
| Everything astronomy-specific (plan IR, registry, executor, gate, PySide UI) | Not reused | - |

## 4. Cases and scope

| ID | Scenario | Outcome |
|---|---|---|
| C-01 | Upload PDF/DOCX/TXT/MD | Queued, then indexed; page numbers for PDF; chunks/embeddings/FTS rows created |
| C-02 | Upload an identical file | Rejected as duplicate with the existing document id |
| C-03 | Update a document (new bytes) | New version indexed, swapped in, old chunks removed from SQLite, FTS and vector store |
| C-04 | Update fails (corrupt file, embedder error) | Old version stays active and searchable; error recorded |
| C-05 | Delete a document | Vectors, FTS rows, chunks, version rows and stored file removed |
| C-06 | Corrupt/empty/scanned file | Ingestion `failed` with a readable error; no partial chunks |
| C-07 | Embedding model or chunking config changed | Document marked stale (fingerprint mismatch); reindex restores it |
| C-08 | App restarted during ingestion | Version marked failed ("interrupted"); retry available |
| C-09 | Question answerable from one document | Answer with verified citations, page and excerpt |
| C-10 | Question needing several documents | Answer cites passages from each |
| C-11 | Not in the library | Status `insufficient`; no invented answer |
| C-12 | Documents disagree | Status `conflict`; both sources shown |
| C-13 | Model cites a passage that was not retrieved | Marker dropped; sentence removed in A3; counted in metrics |
| C-14 | Ollama down / model missing | Typed error with fix hint; library features still work |
| C-15 | Index orphan (vector without chunk row or the reverse) | `check-index` reports; repair removes orphans / flags reindex |

Exclusions: OCR, images/tables understanding, multi-turn memory, accounts/multi-user, cloud sync, agents, paid APIs.

## 5. Design (summary; contracts in `docs/architecture.md` and `docs/api.md`)

Ingestion: upload -> store file -> `document_versions(status=queued)` -> worker: extract -> clean -> chunk -> embed -> write chunks+FTS (one transaction) and vectors -> mark indexed -> (update) swap and purge old.
Query: question -> retrieve (dense | hybrid) -> rerank (A2/A3) -> assess (A3) -> generate (JSON) -> verify citations (A3) -> response with citations, assessment, timings, retrieved passages.
Evaluation: corpus build -> ingest (timed) -> calibrate (dev) -> run arms -> metrics -> JSON summaries + MLflow -> UI.

## 6. File changes

All new under the workspace root; layout: `src/pkb/` (backend), `tests/`, `frontend/`, `eval/`, `scripts/`, `docs/`, `docker/`, `.github/workflows/`, root config files.

## 7-9. Contracts, system effects, efficiency

HTTP API and data schema documented in `docs/api.md` / `docs/architecture.md`. No effect on `astro-agent`. Efficiency: one ingestion job at a time; embedding batch size configurable; retrieval over a personal-scale index (thousands of chunks) is in-process; generation is the dominant cost (estimates only, to be measured).

## 10. Risks

| Risk | Mitigation |
|---|---|
| Nothing can be run on the dev machine (no ChromaDB, models, browser app) | Interfaces + fakes; deterministic components unit-tested; target-PC checklist; claims limited to what was run |
| Verifier over-prunes paraphrases | Measured via `answer_modified_rate`; threshold configurable; documented |
| Assessor thresholds poorly calibrated on a small dev split | `calibrate` reports its own precision/recall; defaults flagged "uncalibrated" in every response |
| Synthetic benchmark favours the system | Documented threat to validity; user should add own questions via the same schema |
| Frontend never compiled here | `tsc --noEmit` with scratch tooling, `node --test` for pure logic, static-render screenshots; real `vite build` on target |
| ChromaDB / sentence-transformers / MLflow API drift | Narrow wrappers; version lower bounds; verification checklist |

## 11. Tests (dev machine; mocked)

Unit: config, text utilities, chunking, extractors (synthetic PDF/DOCX/TXT/MD), database lifecycle, vector store contract (in-memory), retrieval (fusion, hybrid, filters, hydration), reranker interface, assessor and calibration, citation verifier, conflict rules, generation parsing with scripted LLM, QA service per arm, ingestion lifecycle with fault injection, API via TestClient with fakes, benchmark validation (gold spans are verbatim substrings of the corpus), metrics, runner with fake services, MLflow wrapper no-op, frontend pure logic via `node --test`.
Static: `tsc --noEmit`, `compileall`, static-render screenshots.

## 12-13. Build order and checklist

config/errors/logging -> text utils -> db -> extractors/chunking -> embeddings/vectorstore -> ingestion lifecycle -> retrieval/rerank -> llm/prompts/generation -> verification/assessment -> QA service -> API -> corpus/benchmark -> metrics/runner/calibration/MLflow -> CLI -> frontend (tokens, pixel art, components, views) -> visual QA -> scripts/docs/CI/Docker -> tests -> review -> report.

## 14. Limitations

No OCR; PDF page numbers only for text PDFs; DOCX/MD/TXT have sections but no pages; single-turn QA; synthetic benchmark; lexical verifier is stricter than a human on paraphrase; nothing verified on real models or data.

## 16. Open questions

None blocking. The user may later replace the default models/thresholds after the target-PC evaluation.
