# Marginalia: personal knowledge base with evidence-aware RAG

A local-first app that lets you upload your own documents (PDF, DOCX, TXT, Markdown) and ask questions across them. Answers
cite the exact passage (document, version, page, section, highlighted sentence), say so when the evidence is insufficient, show
both sides when sources conflict, and every design choice is measured by a separate, reproducible evaluation harness.

Course project CSDS4004P. Python, FastAPI, React + TypeScript + Vite, Qwen through Ollama, Sentence Transformers, ChromaDB,
SQLite, pytest, MLflow, GitHub Actions. No paid APIs, no cloud, no telemetry.

## What is new here, and what is not

Retrieval-augmented generation, hybrid retrieval, cross-encoder reranking and cited answers are established techniques; this
project does not claim to have invented them. Its contribution is the combination into **evidence-aware RAG with
evaluation-driven optimisation**: an evidence-sufficiency check before generation, a deterministic citation verifier after it,
explicit insufficient and conflict outcomes, and an ablation harness (A0 dense, A1 hybrid, A2 hybrid + rerank, A3 A2 + evidence
checks) with calibrated thresholds, MLflow tracking and a labelled benchmark. See `docs/evidence checks.md`.

## Status (read this first)

The code was written on a machine where running the app, loading models, ingesting real documents and benchmarking were not
allowed. What that means:

* Unit-tested with fakes and synthetic documents: the Python logic, API routes, CLI and the evaluation pipeline end to end with a scripted "oracle" model. Frontend types and pure logic are checked.
* **Not run against real models**: Ollama, Sentence Transformers, ChromaDB, the cross-encoder, MLflow. **No benchmark results exist.** The interface was inspected only through static renders.
* The benchmark labels were written by an AI assistant and need human review before any result is reported.

`docs/limitations.md` lists everything verified, partly verified and unverified. `docs/target pc checklist.md` is the step by step
way to verify it on the PC where the app will run.

## Quick start (Windows 10/11)

Prerequisites: Python 3.11 or 3.12, Node.js 20+, Ollama. Then, in PowerShell in this folder:

```
powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1 -Cpu     (drop -Cpu if you have an NVIDIA GPU)
ollama pull qwen3:8b
powershell -ExecutionPolicy Bypass -File scripts\build_frontend.ps1
.venv\Scripts\python.exe -m pkb doctor
scripts\run_app.bat
```

Full guide with hardware notes: `docs/windows setup.md`.

## Repository map

| Path | Contents |
|---|---|
| `src/pkb/` | Backend: API, ingestion, retrieval, assessment, verification, QA, evaluation harness, CLI |
| `frontend/` | React + TypeScript interface, design system, local pixel art |
| `eval/` | Benchmark (72 questions) and plain-text sources of the 14-document synthetic corpus |
| `tests/` | Unit and regression tests (fakes only) |
| `scripts/` | Windows setup, build, run, test and shortcut scripts |
| `docs/` | Guides and references (below) |
| `docker/`, `.github/` | Optional container files; CI workflow |
| `env.example`, `config.toml.example` | Configuration templates (copy to `.env` / `config.toml`) |

## Documentation

| Document | For |
|---|---|
| `docs/windows setup.md` | Installing and first run |
| `docs/usage guide.md` | Using the three pages and the command line |
| `docs/configuration.md` | Every setting |
| `docs/architecture.md` | Components, data model, flows, decisions |
| `docs/api.md` | HTTP API |
| `docs/evidence checks.md` | Evidence assessment and citation verification |
| `docs/evaluation.md` | Benchmark, arms, metrics, MLflow, how to run |
| `docs/troubleshooting.md` | Errors and fixes |
| `docs/target pc checklist.md` | Verifying on the real machine |
| `docs/limitations.md` | Known limits, verified and unverified |
| `docs/reuse report.md` | What came from the astronomy project and what is new |
| `docs/design system.md` | Visual language and what was inspected |
| `docs/test report.md` | Tests that were executed, with results |

## Privacy

Documents, index, history and logs stay in `data/` and `logs/`. The only network use is downloading the two small Sentence
Transformers models from Hugging Face once, and pulling the language model with Ollama. The app binds to `127.0.0.1` and has no
login. These folders and your `.env` are ignored by git and must not be shared; the project folder as shipped contains no
documents, model weights, indexes or credentials.
