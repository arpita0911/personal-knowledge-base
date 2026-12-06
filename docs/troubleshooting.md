# Troubleshooting

Start with `.venv\Scripts\python.exe -m pkb doctor`, then look at `logs\pkb.log`. Messages in the app have a stable `code`
(shown in `docs/api.md`); find yours below. Everything here comes from the code's error handling and has not been reproduced
on a real machine yet.

| Symptom or code | Cause | What to do |
|---|---|---|
| Sidebar says **Ollama is not running**; answers say `llm_unavailable` | Ollama is not started, or `PKB_OLLAMA_HOST` is wrong. | Start Ollama (tray app or `ollama serve`). Open http://localhost:11434 in a browser: it should say "Ollama is running". |
| **Model not installed**; `llm_model_missing` | The model named in `PKB_LLM_MODEL` is not pulled. | `ollama pull qwen3:8b` (or the name you set). Compare with `ollama list`. |
| `llm_bad_response`, or answers that look empty | The model did not return the requested JSON, often a very small model or too little context. | Try again; use a larger Qwen tag; keep `PKB_THINK=false`; check `PKB_NUM_CTX` is at least 8192. |
| Requests time out | CPU-only or a busy machine. | Raise `PKB_REQUEST_TIMEOUT_S`; use a smaller model; close other heavy programs. |
| Sidebar says **Index libraries missing**; `embedding_failed` | `sentence-transformers` or `chromadb` is not installed, or the embedding model could not be downloaded. | Re-run `scripts\setup_windows.ps1`. The first use needs internet to download the model from Hugging Face. |
| `setup_windows.ps1` fails while installing | No network, an old pip, or not enough disk. | Read the message above the red text; free disk space; re-run. Use `-Cpu` to avoid the large GPU build of PyTorch. |
| Python not found by the setup script | Python is not 3.11 or 3.12, or not on PATH. | Reinstall from python.org and tick "Add python.exe to PATH". |
| `run_app.bat` says the web interface has not been built | `frontend\dist` is missing. | Run `scripts\build_frontend.ps1` (needs Node.js). |
| The browser shows JSON or `Not Found` for `/` | The app is running without a built interface. | Build it as above, or use the Vite dev server. |
| `unsupported_file` | Not a PDF, DOCX, TXT or MD file (or the extension does not match). | Convert the file. Old `.doc` files are not supported. |
| `file_too_large` | Over `PKB_MAX_UPLOAD_MB`. | Raise the limit or split the file. |
| `extraction_failed`: "No extractable text" | A scanned PDF with no text layer. | OCR is not part of this app; run OCR with another tool first. |
| `extraction_failed`: password-protected | An encrypted PDF. | Remove the password with another tool. |
| `duplicate_document` | The identical file is already in the library. | Use the existing document, or replace it with a newer version. |
| `busy` | You started a second operation on a document that is still processing. | Wait for the card to finish. |
| Card says **Needs reindex** | Chunking or embedding settings changed after the document was indexed. | Click re-index. |
| Answers cite stale or deleted text | Should not happen: re-indexing and deleting remove old passages. | Run `python -m pkb check-index`; if it reports problems run it with `--repair` and tell the project team, because this would be a bug. |
| Every answer says "not enough evidence" | The evidence thresholds are too strict for your collection, or the library is tiny. | Compare with configuration A2 in the Ask menu. Check the meters under "How this answer was built". Re-calibrate (`docs/evidence checks.md`) with questions of your own. |
| An answer says some sentences were removed | The citation check found claims its passages did not support. | Open the sources; if the removed sentences were right, the check is too strict for your wording: lower `PKB_SUPPORT_MIN` a little and re-test. |
| Port 8000 already in use | Another program, or a second copy of this app. | Close it, or set `PKB_PORT` (and edit the port in `scripts\run_app.bat`). |
| Slow first answer | Models are loading into memory. | Normal on the first request; later requests are faster (`PKB_KEEP_ALIVE`). |
| `ruff` or `pytest` not found | Dev tools not installed. | `scripts\run_tests.ps1` installs `requirements-dev.txt`. |

To start from a clean state, close the app and delete the `data` folder (this removes all documents, the index and history).
