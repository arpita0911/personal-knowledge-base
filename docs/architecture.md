# Architecture

One Python process (FastAPI) serves the JSON API and the built React interface. A separate command line harness runs the
evaluation. Everything is local; the only network peer is the Ollama server on the same machine. The diagram is
`architecture.svg` / `architecture.png` in the project root (editable source `architecture.json`).

```
React UI  --HTTP/JSON-->  FastAPI  -->  Services (composition root)
                                          |-- IngestionService + one background worker
                                          |-- Retriever  --> SQLite FTS5 (BM25)  +  ChromaDB (vectors)  + cross-encoder
                                          |-- QAService  --> Ollama (Qwen) , assessor , citation verifier
                                          '-- Database (SQLite: documents, versions, chunks, history)
CLI  (serve | ingest | query | check-index | doctor | eval ...)  -->  the same Services
Evaluation harness (CLI only) --> own library data/eval_library --> metrics --> JSON runs + MLflow --> read by the UI
```

## Modules (`src/pkb`)

| Module | Responsibility |
|---|---|
| `config.py`, `errors.py`, `logging_setup.py` | Settings table, typed errors, logging. |
| `services.py` | Composition root. Builds the object graph; tests inject fakes for the language model, embedder, vector store and reranker. |
| `db.py` | SQLite (WAL) schema and queries: `documents`, `document_versions`, `chunks` (immutable rows), `chunks_fts` (FTS5, porter stemming, kept in step by insert/delete triggers), `queries` (history), `collections`, `meta`. |
| `ingestion/` | `extractors` (PDF per page, DOCX, MD, TXT) → `clean` → `chunking` (sentence-aware, offsets) → `pipeline` (lifecycle) → `manager` (single worker). |
| `embeddings.py`, `vectorstore.py`, `rerank.py` | Interfaces and implementations: Sentence Transformers, ChromaDB (one collection per embedder fingerprint, cosine), cross-encoder; hashing embedder, in-memory store and lexical reranker for tests. |
| `retrieval.py` | Dense or hybrid retrieval, reciprocal rank fusion (k = 60), optional reranking, hydration from active chunks only. |
| `assessment.py`, `verification.py` | Evidence sufficiency before generation; citation verification after (`docs/evidence checks.md`). |
| `prompts.py`, `generation.py`, `llm.py` | Versioned prompt and JSON schema (`answer-v1`), generation, Ollama client. |
| `qa.py` | One code path for four arms A0 to A3 expressed as feature flags. |
| `api/` | Routes and request models (`docs/api.md`). |
| `evaluation/` | Benchmark schema and validation, corpus builder, metrics, calibration, judge, MLflow tracker, resource sampler, runner. |
| `cli.py` | Command line entry point. |

## Document lifecycle

1. **Register.** Validate type and size, hash the bytes, refuse duplicates, store the file, create the document and a version row (`queued`).
2. **Process** (worker, one at a time). Extract text per page or section → clean → chunk → embed the new chunks → write their vectors → in **one SQLite transaction** insert the new chunks, delete the previous version's chunks and set `active_version`. Only after that swap are the old vectors and the old stored file removed. A failure rolls back the new vectors and chunks and marks the version `failed` with a reason; an older active version stays searchable.
3. **Retrieval only trusts SQLite.** Vector hits are hydrated from chunks of active versions, so a stale vector is invisible even before `check-index --repair` removes it.
4. **Delete** removes chunks (FTS rows follow by trigger), vectors and stored files.
5. **Re-index** re-runs step 2 on the stored file with current settings. A document's fingerprint (chunking, embedding, extractor versions) shows *Needs reindex* when it no longer matches.
6. **Start-up recovery** marks versions that were mid-processing during a crash or restart as failed (retry is offered) and re-submits versions that were still queued.

## Question flow (A3)

question → retrieve (dense and BM25 → fuse → rerank, scoped to chosen documents or shelf) → **assess evidence** (stop here with *insufficient* if too weak) → generate JSON with `[S#]` markers → **verify citations** (drop unsupported or uncited claims, renumber, rebuild citations from stored passages; require two documents for a conflict) → response with status, citations, assessment, timings → saved to history.

## Key decisions

* **Plain SQLite plus ChromaDB, no ORM.** One file of truth for what is searchable; Chroma is an index, not a source of truth.
* **Immutable chunk rows and versioned documents** give atomic updates without half-indexed states.
* **Arms are flags over one path**, so ablations differ only in the component being tested.
* **Deterministic checks (assessment, verification) rather than extra model calls**: reproducible, testable, free; the cost is lexical limits (`docs/limitations.md`).
* **Evaluation is a separate CLI with its own library**, so benchmark data never mixes with personal documents and the UI cannot trigger long jobs.
* **Local-only**: no paid API, no telemetry, localhost binding by default.
