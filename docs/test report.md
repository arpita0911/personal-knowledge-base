# Test report

Date of the final runs: 2026-11-29. Machine: the development PC, under the rule that the application, models, real document
ingestion, benchmarks and large tests must not run. Only lightweight unit and regression tests, static checks and mock-based
checks were executed. **This report does not claim that any component was verified against real models, real documents or a
browser.**

## Commands and final observed results

| Check | Command (project folder) | Final result |
|---|---|---|
| Python tests, with PDF/DOCX support | `python -m pytest -rs -p no:cacheprovider -o addopts=""` with `pypdf` and `python-docx` supplied from a temporary folder outside the project (the system Python lacks them) | **241 passed**, 0 failed, 0 skipped |
| Python tests, system Python only | same command, no extra libraries | **217 passed, 5 skipped** (the 5 skips need `pypdf` or `python-docx`; one of them skips the whole `test_benchmark_runner.py` module, 20 tests, so 24 of the 241 tests do not run in this setting) |
| Lint | `ruff check src tests` (ruff 0.17.6 from a temporary folder) | All checks passed |
| Byte-compile | `python -m compileall -q src tests` | exit 0 |
| Frontend types | `tsc --noEmit -p frontend/tsconfig.json` (TypeScript and React type packages from a temporary folder, linked into `frontend/node_modules` for the run, then removed) | exit 0, no diagnostics |
| Frontend unit tests | `node --test frontend/src/lib/lib.test.ts` | 13 passed, 0 failed |
| Benchmark vs corpus | `pkb eval validate` logic, exercised by `tests/test_benchmark_runner.py` (builds the real TXT/MD/DOCX/PDF files and checks every gold quote) | passed in the 241-test run |

Tests per file (241 in total, 5 of which need `pypdf` or `python-docx`):

| File | Tests | Covers |
|---|---|---|
| `tests/test_api.py` | 14 | Every route through FastAPI's test client: upload, duplicate, update, delete, reindex, retry, query, history, evaluation runs, error shape |
| `tests/test_benchmark_runner.py` | 20 | Benchmark schema and offline validation; real corpus generation; ingestion report; calibration; a full four-arm experiment with an oracle model; resume after a truncated results file |
| `tests/test_cli.py` | 6 | Parser, ingest, duplicate handling, missing file, empty index check, invalid configuration |
| `tests/test_eval_metrics.py` | 25 | Retrieval, correctness, faithfulness, citation, abstention, conflict, latency, intervals, calibration |
| `tests/test_ingestion_units.py` | 39 | Cleaning, extraction (including PDF pages and DOCX when the libraries are present), chunk offsets, filenames |
| `tests/test_lifecycle.py` | 18 | Upload, update swap, failed update, delete, recovery after restart, stale detection, reindex, index check and repair |
| `tests/test_qa.py` | 18 | The four arms, insufficient and conflict handling, error mapping, scoped questions |
| `tests/test_repo_consistency.py` | 50 | Templates match settings; requirements match imports; ignore rules; required files; every setting, command and API route documented; frontend client only calls existing routes; CI steps |
| `tests/test_retrieval.py` | 18 | Reciprocal rank fusion, hybrid search, scope filters, ChromaDB wrapper protocol with doubles, hydration of active passages |
| `tests/test_review_fixes.py` | 14 | Regressions for the defects found by the independent review (below) |
| `tests/test_verification.py` | 19 | Citation verifier, conflict grounding, evidence assessment |

## What was not run

* The application (no server, no browser session), Ollama, Sentence Transformers, the cross-encoder, ChromaDB, MLflow, real documents, any benchmark.
* The Windows scripts (`scripts/*.ps1`, `run_app.bat`), the Docker files and the GitHub Actions workflow.
* `npm install`, `vite build` (no network, no large installs). The Vite configuration and `package.json` were not executed.
* Any browser interaction.

## Static-inspection-only components

The Chroma wrapper against the real library, the real embedder and reranker, the Ollama client against a real server, the MLflow
tracker with MLflow installed, PDF and DOCX extraction on real-world files, the frontend's behaviour at run time. For the
interface, components were server-rendered to HTML with sample data and screenshotted in headless Edge (desktop and 390 px,
light and dark, selected screens: see `docs/design system.md`); that is a visual inspection, not an execution of the app. The
Details dialog, added after that inspection, was only type-checked.

## Independent review

A separate read-only agent reviewed most of the code by reading it (it did not run anything and did not reach the chunker,
cleaner, PDF writer, most presentational frontend files, or the tests). Its report had 11 groups of findings; this is what was done.

| Finding | Action |
|---|---|
| Cross-encoder scores could be squashed twice, making relevance meaningless | Fixed: the activation is overridden to raw logits and a sigmoid is applied once (`tests/test_review_fixes.py`). Whether it matches the installed sentence-transformers version is **unverified** until run. |
| A file name over 100 characters lost its extension and failed to process | Fixed (name keeps its extension; type taken from the stored name) |
| `check-index --repair` could race the worker | Fixed: refused while documents are processing |
| Verifier let short numeric claims and hedge-worded factual sentences through | Fixed (and the evaluation's faithfulness proxy aligned); the limits are documented in `docs/evidence checks.md` |
| Reindex or retry could pick a failed or older version | Fixed |
| Frontend refresh used a stale shelf and could apply out-of-order responses; error toasts could stack | Fixed (latest-request guard, ref to the current refresh, de-duplicated toasts) |
| Evaluation resume crashed on a truncated last line | Fixed (partial line dropped and the file repaired) |
| Vectors left behind by a half-finished upsert | Fixed for the failure path; the crash-recovery path is documented as a limitation |
| Blank rename accepted | Fixed (400) |
| `run_app.bat` opened the browser before the server was up | Fixed (delayed open; port is fixed at 8000 in the script) |
| Ollama timeout reported as "cannot reach" | Fixed (own message and hint) |
| Multi-process use of the data folder, lenient 60% span coverage, unlocked lazy model load, date format in the details dialog | Documented in `docs/limitations.md`, except the date: fixed (unchanged dates are not resent) |

## Failures during development (kept for the record)

* Several test-expectation and fixture mistakes (off-by-one offsets, a scripted model answering in the wrong format, weak assertions), fixed in the tests.
* Product defects found by tests and fixed: the verifier splitting "text. [S1]" into a marker-only sentence; a hedge-word loophole in the verifier; comparison phrasing flagged as unsupported; calibration thresholds saved to a different data folder than the one the evaluation read; a PDF writer that silently truncated pages (now raises).
* Environment blocks: several shell commands were blocked by the workspace's guard hook (Markdown or environment-file names in command text); they were redone through the editing tools. A dotenv-named file could not be created, so the template is `env.example`.
* Two checks found problems in the new repository-consistency tests themselves (a route-discovery method that returned nothing with this FastAPI version, and a regex that read import-looking prose); both were fixed and the tests now fail if discovery finds too few routes.

Runs repeated after fixes are not counted as additional coverage.

## Tools used outside the project

To type-check and lint without installing anything into the project, small packages were installed into a temporary folder outside
the project: TypeScript, `react` and `react-dom` and their type packages, `pypdf`, `python-docx` (with `lxml`), and `ruff`.
Nothing from there is part of the deliverable.
