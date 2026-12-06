# Configuration reference

Settings are read in this order; the first one that is set wins:

1. real environment variables (`PKB_*`)
2. the `.env` file in the project folder (copy of `env.example`)
3. `config.toml` in the project folder (copy of `config.toml.example`; keys are the lower-case names in the second column)
4. built-in defaults (the values below)

Everything is local. No setting holds a secret, and the app never contacts a paid or remote service. A bad value stops
start-up with a message naming the setting (for example `PKB_ARM must be one of ...`).

## Server and folders

| Variable | toml key | Default | Meaning |
|---|---|---|---|
| `PKB_HOST` | `host` | `127.0.0.1` | Address to listen on. Keep it on localhost unless you understand the exposure: the app has no login. |
| `PKB_PORT` | `port` | `8000` | Port. `scripts\run_app.bat` opens port 8000; change that file too if you change this. |
| `PKB_CORS_ORIGINS` | `cors_origins` | `http://localhost:5173,http://127.0.0.1:5173` | Origins allowed to call the API (only needed for the Vite dev server). |
| `PKB_STATIC_DIR` | `static_dir` | `frontend/dist` | Folder with the built web interface. |
| `PKB_DATA_DIR` | `data_dir` | `data` | Everything the app creates: database, uploaded files, vector index, evaluation runs, MLflow store, calibration. |
| `PKB_LOG_DIR` | `log_dir` | `logs` | Log files (`pkb.log`). |
| `PKB_EVAL_DIR` | `eval_dir` | `eval` | Where the benchmark (`benchmark.yaml`) and synthetic corpus sources (`corpus_src`) live. |
| `PKB_LOG_LEVEL` | `log_level` | `INFO` | Python log level. |
| `PKB_MAX_UPLOAD_MB` | `max_upload_mb` | `50` | Largest accepted upload. |

## Language model (Ollama)

| Variable | toml key | Default | Meaning |
|---|---|---|---|
| `PKB_OLLAMA_HOST` | `ollama_host` | `http://localhost:11434` | Ollama server. |
| `PKB_LLM_MODEL` | `llm_model` | `qwen3:8b` | Model name as shown by `ollama list`. Smaller machines can use a smaller Qwen tag. |
| `PKB_THINK` | `think` | `false` | `false` turns Qwen3 thinking off (faster, steadier structured output); `true` turns it on; `unset` leaves the model default. |
| `PKB_KEEP_ALIVE` | `keep_alive` | `10m` | How long Ollama keeps the model in memory after a request. |
| `PKB_REQUEST_TIMEOUT_S` | `request_timeout_s` | `180` | Per-request timeout. Raise it on a CPU-only machine. |
| `PKB_TEMPERATURE` | `temperature` | `0.0` | Sampling temperature. 0 keeps answers as repeatable as the model allows. |
| `PKB_TOP_P` | `top_p` | `0.9` | Nucleus sampling. |
| `PKB_SEED` | `seed` | `42` | Sampling seed. |
| `PKB_NUM_CTX` | `num_ctx` | `8192` | Context window (at least 2048). |
| `PKB_NUM_PREDICT` | `num_predict` | `1024` | Maximum answer tokens (at least 64). |

## Embeddings and reranking

| Variable | toml key | Default | Meaning |
|---|---|---|---|
| `PKB_EMBEDDING_BACKEND` | `embedding_backend` | `sentence-transformers` | `sentence-transformers`, or `hashing` (a model-free test mode with poor retrieval quality; not for real use). |
| `PKB_EMBEDDING_MODEL` | `embedding_model` | `BAAI/bge-small-en-v1.5` | Sentence Transformers model name, downloaded on first use. |
| `PKB_EMBEDDING_DEVICE` | `embedding_device` | `auto` | `auto`, `cpu` or `cuda`. |
| `PKB_EMBEDDING_BATCH_SIZE` | `embedding_batch_size` | `32` | Lower it if memory is tight. |
| `PKB_EMBEDDING_QUERY_PREFIX` | `embedding_query_prefix` | `Represent this sentence for searching relevant passages: ` | Instruction prepended to questions (not to documents), as the BGE models expect. Set empty for models without one. |
| `PKB_RERANKER_BACKEND` | `reranker_backend` | `cross-encoder` | `cross-encoder` or `none`. With `none`, configurations A2 and A3 keep the hybrid order. |
| `PKB_RERANKER_MODEL` | `reranker_model` | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Cross-encoder model name. |
| `PKB_RERANKER_DEVICE` | `reranker_device` | `auto` | `auto`, `cpu` or `cuda`. |
| `PKB_RERANK_TOP_N` | `rerank_top_n` | `20` | How many fused candidates the reranker scores. Must be at least `PKB_FINAL_TOP_K`. |

## Vector store and chunking

| Variable | toml key | Default | Meaning |
|---|---|---|---|
| `PKB_VECTOR_BACKEND` | `vector_backend` | `chroma` | `chroma` (persistent) or `memory` (tests only; nothing is kept). |
| `PKB_CHUNK_CHARS` | `chunk_chars` | `900` | Target passage size in characters (at least 200). |
| `PKB_CHUNK_OVERLAP_CHARS` | `chunk_overlap_chars` | `150` | Overlap between neighbouring passages; must be below half of the chunk size. |
| `PKB_MIN_CHUNK_CHARS` | `min_chunk_chars` | `120` | A trailing passage shorter than this is merged into the one before it. |

Changing any chunking or embedding setting makes existing documents show **Needs reindex**; use the re-index button.
Passages and vectors are never mixed between settings: each embedding model has its own vector collection.

## Retrieval and answering

| Variable | toml key | Default | Meaning |
|---|---|---|---|
| `PKB_DENSE_TOP_K` | `dense_top_k` | `20` | Candidates from vector search. |
| `PKB_SPARSE_TOP_K` | `sparse_top_k` | `20` | Candidates from full-text (BM25) search. |
| `PKB_RRF_K` | `rrf_k` | `60` | Reciprocal rank fusion constant. |
| `PKB_FINAL_TOP_K` | `final_top_k` | `6` | Passages given to the language model. |
| `PKB_ARM` | `arm` | `A3` | Default configuration: `A0` dense, `A1` hybrid, `A2` hybrid + rerank, `A3` A2 + evidence assessment + citation verification. |
| `PKB_SUPPORT_MIN` | `support_min` | `0.6` | Share of a sentence's content words that must appear in the passages it cites for the sentence to count as supported (A3). |

## Experiment tracking

| Variable | toml key | Default | Meaning |
|---|---|---|---|
| `PKB_MLFLOW_TRACKING_URI` | `mlflow_tracking_uri` | empty | Empty uses a local SQLite store at `<data dir>/mlflow.db`. |
| `PKB_MLFLOW_EXPERIMENT` | `mlflow_experiment` | `pkb-rag-evaluation` | Experiment name. |
| `PKB_EVAL_REPEATS` | `eval_repeats` | `1` | Repeats per question in an evaluation run (the `--repeats` option overrides it). |

## Files the app creates under the data folder

| Path | Contents |
|---|---|
| `pkb.db` | SQLite: documents, versions, passages, full-text index, history, shelves. |
| `files/` | Stored copies of uploaded originals. |
| `chroma/` | Persistent vector index. |
| `calibration.json` | Evidence-assessment thresholds written by `pkb eval calibrate`. |
| `eval_library/`, `eval_corpus/`, `eval_runs/` | The isolated evaluation library, generated synthetic corpus and finished runs. |
| `mlflow.db`, `mlartifacts/` | MLflow store (when no tracking URI is set). |

Delete the whole data folder to reset the app. Do not copy it between machines: it holds your documents and an index tied to the
embedding model that built it.
