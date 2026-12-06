# Target PC verification checklist

Work through this on the PC where the app will actually run. It turns "implemented" into "verified". Record the result and the
date next to each line; anything that fails goes into the project report as a finding, not away.

PC: ________________   Date: ____________   Tester: ____________   CPU / RAM / GPU: ____________________

## A. Install

| # | Step | Expected | Result |
|---|---|---|---|
| A1 | Python 3.11 or 3.12 present (`python --version`) | version printed | |
| A2 | `scripts\setup_windows.ps1` (add `-Cpu` without NVIDIA) | ends "Python environment ready" | |
| A3 | `ollama pull qwen3:8b` | model listed by `ollama list` | |
| A4 | `scripts\build_frontend.ps1` | `frontend\dist\index.html` exists | |
| A5 | `.venv\Scripts\python.exe -m pkb doctor` | ends `READY` | |
| A6 | `scripts\run_tests.ps1 -Frontend` | pytest, ruff, tsc and node tests pass | |

## B. The app

| # | Step | Expected | Result |
|---|---|---|---|
| B1 | `scripts\run_app.bat` | browser opens Marginalia; sidebar shows "Model ready" | |
| B2 | Upload a small PDF, a DOCX, a TXT and an MD file | each card goes Waiting, Reading, Shelved; passage counts non-zero; PDF shows page count | |
| B3 | Upload the same file again | refused as a duplicate | |
| B4 | Upload a scanned or empty PDF | card shows Failed with a reason; Try again works after fixing | |
| B5 | Inspect passages of a PDF | page numbers match the PDF | |
| B6 | Ask a question one document answers | answer with chips; clicking a chip shows the correct page and highlights the supporting sentence | |
| B7 | Ask something your documents cannot answer | amber "Not enough evidence", no invented answer | |
| B8 | Upload two documents that disagree, ask about it | lavender "The sources disagree" with both sources | |
| B9 | Ask a question that needs two documents | citations from both | |
| B10 | Replace a document with a changed version, then ask about the changed fact | new fact only; old text is not cited; `pkb check-index` reports ok | |
| B11 | Delete a document, ask about its content | not found; `check-index` ok; file gone from `data\files` | |
| B12 | Change `PKB_CHUNK_CHARS`, restart | cards show Needs reindex; re-index clears it | |
| B13 | Stop Ollama, ask a question | rose error naming Ollama, with a hint; app keeps working | |
| B14 | Try keyboard only: Tab to the upload box, Enter, Escape in a dialog | works | |
| B15 | Toggle theme; resize to phone width | both usable | |

## C. Evaluation

| # | Step | Expected | Result |
|---|---|---|---|
| C1 | `pkb eval validate` | "benchmark is consistent with the corpus" | |
| C2 | A person reviews the benchmark (`docs/evaluation.md`) | labels confirmed or corrected | |
| C3 | `pkb eval ingest`, `pkb eval calibrate`, `pkb eval run --label first-run` | run completes; Experiments page lists it | |
| C4 | Open MLflow (`python -m mlflow ui --backend-store-uri sqlite:///data/mlflow.db`) | four runs with parameters and metrics | |
| C5 | Repeat with `--repeats 3` on a few questions | reproducibility reported | |

## D. Record

Peak memory, ingestion time per document and median answer time are in the run summary. Copy them, with the model digest, into
your report. Do not publish numbers from before the benchmark was reviewed.
