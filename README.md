# Marginalia: personal knowledge base

A local-first app for asking questions about your own documents (PDF, DOCX, TXT, Markdown). Every answer cites the exact
passage it came from (document, page, highlighted sentence). When the documents do not contain enough evidence the app says so,
and when two documents disagree it shows both sides.

Everything runs on your computer: Python and FastAPI, a React interface, Ollama for the language model, Sentence Transformers
for embeddings and reranking, ChromaDB and SQLite for storage. No paid APIs, no cloud, no telemetry.

## How it works

1. **Ingest.** Each document is read, split into passages and indexed for both semantic (vector) and keyword search.
2. **Retrieve.** A question is matched against the passages with hybrid search, then reranked by a cross-encoder.
3. **Check the evidence.** If the passages do not cover the question, the app declines instead of guessing.
4. **Answer and verify.** The language model answers from the passages only; each sentence is checked against the passage it
   cites, and unsupported sentences are removed.

Details: `docs/architecture.md` and `docs/evidence checks.md`.

## Requirements

| | |
|---|---|
| OS | Windows 10/11 (setup scripts are PowerShell and batch files) |
| Python | 3.11 or 3.12 |
| Node.js | 20 or newer (to build the interface once) |
| Ollama | https://ollama.com/download |
| RAM / disk | 8 GB RAM minimum, about 10 GB disk for models |

An NVIDIA GPU makes answers much faster. Without one, use a small model (see [Choosing a model](#choosing-a-model)).

## Startup

Run these in PowerShell from the project folder. Steps 1 to 3 are one-time setup.

**1. Install the Python environment**

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1 -Cpu
```

Drop `-Cpu` if you have an NVIDIA GPU. This creates `.venv`, installs the dependencies and creates `.env` from `env.example`.

**2. Pull a language model**

```powershell
ollama pull qwen3:8b
```

For a computer without a GPU, pull a smaller one instead, for example `ollama pull qwen2.5:3b-instruct`, and set it in `.env`
(see below).

**3. Build the web interface**

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_frontend.ps1
```

**4. Check the setup**

```powershell
.\.venv\Scripts\python.exe -m pkb doctor
```

It should end with `READY`. If not, see `docs/troubleshooting.md`.

**5. Start the app**

```powershell
scripts\run_app.bat
```

or, without the batch file:

```powershell
.\.venv\Scripts\python.exe -m pkb serve
```

Open http://127.0.0.1:8000. Ollama must be running (it starts with Windows, or run `ollama serve`). Stop the app with Ctrl+C.
The first start downloads the two small embedding and reranking models from Hugging Face; the first question also takes longer
while the language model loads.

## Using the app

* **Library:** drag documents in. Each one is read and indexed in the background. You can rename, replace with a newer
  version, re-index, inspect its passages, tag, add a date, or remove it. Shelves group documents into collections.
* **Ask:** type a question. The answer shows numbered citations; open one to read the passage with the supporting sentence
  highlighted. **Earlier questions** (top right) reopens past answers.
* After changing chunking or embedding settings, documents show **Needs reindex**; click the refresh icon on each.

Tips for good answers: ask specific questions that name what you are looking for ("What was my SGPA in semester 5?") rather
than vague ones ("summarise my documents"). Set a document date from the tag button on its card so the app can say which of two
disagreeing sources is newer.

The three answering configurations, selectable next to the Ask button:

| | |
|---|---|
| A1 Hybrid | Vector and keyword search. No evidence check. |
| A2 Hybrid + rerank | Adds cross-encoder reranking. |
| A3 Evidence-aware (default) | Adds the evidence check and citation verification. Use this one. |

## Choosing a model

Set the model and limits in `.env` (created by the setup script). Restart the app after editing.

| Setting | Default | Notes |
|---|---|---|
| `PKB_LLM_MODEL` | `qwen3:8b` | Good quality; needs a GPU or patience. |
| `PKB_REQUEST_TIMEOUT_S` | `180` | Raise to `600` on CPU-only machines. |
| `PKB_FINAL_TOP_K` | `6` | Passages sent to the model. Lower (for example `4`) to answer faster. |

Example for a CPU-only laptop:

```
PKB_LLM_MODEL=qwen2.5:3b-instruct
PKB_REQUEST_TIMEOUT_S=600
PKB_FINAL_TOP_K=4
```

Every setting is listed in `docs/configuration.md`.

## Command line

```powershell
.\.venv\Scripts\python.exe -m pkb ingest path\to\file.pdf     # add documents
.\.venv\Scripts\python.exe -m pkb query "your question"       # ask from the terminal
.\.venv\Scripts\python.exe -m pkb check-index                 # verify the indexes (add --repair to fix)
.\.venv\Scripts\python.exe -m pkb doctor                      # check Ollama, models and libraries
```

Close the app before running `ingest` or `check-index --repair`; the app and the command line must not use the same data
folder at the same time.

## Development

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest                          # backend tests
cd frontend; npm install; npm test; npm run dev              # frontend tests and dev server (http://localhost:5173)
```

The backend tests use fakes and need no models. An evaluation harness (`python -m pkb eval ...`, see `docs/evaluation.md`)
measures retrieval and answer quality on a labelled benchmark.

## Repository map

| Path | Contents |
|---|---|
| `src/pkb/` | Backend: API, ingestion, retrieval, evidence checks, verification, QA, evaluation harness, CLI |
| `frontend/` | React + TypeScript interface |
| `eval/` | Benchmark questions and the synthetic corpus used by the evaluation harness |
| `tests/` | Unit and regression tests |
| `scripts/` | Windows setup, build, run and test scripts |
| `docs/` | Guides and references |
| `docker/`, `.github/` | Optional container files and the CI workflow |
| `env.example`, `config.toml.example` | Configuration templates |

## Documentation

| Document | Contents |
|---|---|
| `docs/windows setup.md` | Installation and first run |
| `docs/usage guide.md` | Using the interface and the command line |
| `docs/configuration.md` | Every setting |
| `docs/architecture.md` | Components, data model and flows |
| `docs/api.md` | HTTP API |
| `docs/evidence checks.md` | Evidence assessment and citation verification |
| `docs/evaluation.md` | Benchmark, metrics and how to run it |
| `docs/troubleshooting.md` | Errors and fixes |
| `docs/limitations.md` | Known limits |

## Privacy

Documents, index, history and logs stay in `data/` and `logs/` on your computer. The only network use is downloading the
embedding and reranking models from Hugging Face once, and pulling the language model with Ollama. The app listens on
`127.0.0.1` only and has no login. `data/`, `logs/` and `.env` are ignored by git; do not share them.
