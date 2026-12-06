# Windows setup guide

This guide takes a Windows 10 or 11 PC from nothing to a running app. The project folder is self-contained: copy it (without
`.venv`, `frontend\node_modules`, `data` or `logs`) and follow these steps on the new machine. Nothing is installed globally by
the project's own scripts.

> Not yet verified on a real machine. These steps were written from the code and the astro-agent project's proven setup flow,
> but have not been executed. Use `docs/target pc checklist.md` to record what actually works on your PC.

## 1. Hardware

Approximate figures; actual use depends on the model and your documents (UNVERIFIED, measure with `eval run`, which records peak memory).

| | Minimum (works, slow) | Comfortable |
|---|---|---|
| RAM | 16 GB | 16 GB or more |
| GPU | none (CPU fallback) | NVIDIA with 8 GB VRAM or more for `qwen3:8b` |
| Disk | about 15 GB free (Python packages, models, index) | 25 GB |
| Network | needed once to install and download models; the app runs offline afterwards | |

* **CPU-only**: the answer step is the slow part (tens of seconds per answer for an 8B model is plausible). For a smaller or slower machine set `PKB_LLM_MODEL` to a smaller Qwen tag, raise `PKB_REQUEST_TIMEOUT_S`, and optionally set `PKB_RERANKER_BACKEND=none` (see `docs/configuration.md`).
* Embedding and reranking models are small and run on CPU without trouble. `PKB_EMBEDDING_DEVICE=cpu` forces it.

## 2. Install the prerequisites

| Tool | Version | Where | Notes |
|---|---|---|---|
| Python | 3.11 or 3.12 | python.org/downloads/windows | Tick **Add python.exe to PATH**. |
| Node.js | 20 or newer (LTS) | nodejs.org | Only needed to build the web interface once. |
| Ollama | current | ollama.com/download/windows | Runs the language model locally. |

## 3. Get the project onto the PC

Unzip the project folder anywhere with a short path, for example a folder called `pkb` directly under the drive root. Do not unzip into OneDrive-synced folders: the
database and vector index are written continuously.

## 4. Set up Python

Open PowerShell in the project folder:

```
powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1
```

On a PC without an NVIDIA GPU add `-Cpu` to install the much smaller CPU-only PyTorch first:

```
powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1 -Cpu
```

This creates `.venv`, installs `requirements.txt` and the project, and copies `env.example` to `.env` (the file you edit to
change settings). It needs a network connection and several gigabytes of downloads, mostly PyTorch.

## 5. Install the language model

```
ollama pull qwen3:8b
```

This downloads several gigabytes. To use another model, pull it and set `PKB_LLM_MODEL` in `.env` to the same name.

## 6. Build the web interface

```
powershell -ExecutionPolicy Bypass -File scripts\build_frontend.ps1
```

This runs `npm install` and `npm run build`, producing `frontend\dist`. Repeat only if the frontend source changes.

## 7. First check, then run

```
.venv\Scripts\python.exe -m pkb doctor
```

It prints the status of Ollama, the model, the embedding library and the vector store, and ends with `READY` or
`NOT READY - see docs/troubleshooting.md`.

The first time the app embeds a document or answers a question with reranking, **Sentence Transformers downloads the embedding
model and the cross-encoder from Hugging Face** (small, about a few hundred megabytes together). That needs a network connection
once; afterwards they are cached in the `.cache\huggingface` folder of your Windows user profile and work offline. For a PC that will never be online,
copy that cache folder from a connected PC and set `HF_HUB_OFFLINE=1`.

Start the app by double-clicking `scripts\run_app.bat` (it opens http://127.0.0.1:8000), or from PowerShell:

```
.venv\Scripts\python.exe -m pkb serve
```

`scripts\create_shortcut.ps1` puts a **Marginalia** shortcut on the desktop.

## 8. Optional

* **Tests** (no models needed): `powershell -ExecutionPolicy Bypass -File scripts\run_tests.ps1` (add `-Frontend` for the TypeScript checks).
* **Developer mode** for the interface with hot reload: run `python -m pkb serve` in one window and `scripts\dev_frontend.ps1` in another, then open http://localhost:5173.
* **Docker** (optional alternative; not the supported Windows route and not tested): `docker/compose.yaml`.
* **Evaluation**: see `docs/evaluation.md`.

## 9. What to copy when moving to another PC

Copy the project folder **without** `.venv`, `frontend\node_modules`, `frontend\dist` (rebuilt in step 6), `data`, `logs` and
`.env` if it holds machine-specific settings. Your documents and index stay on the old PC by design; upload the documents again
on the new one.
