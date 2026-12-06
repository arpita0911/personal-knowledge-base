# Known limitations and unverified functionality

## What has and has not been verified

The code was written on a machine where running the application, loading models, ingesting real documents and running
benchmarks were not allowed. So:

| Area | Status |
|---|---|
| Python logic: ingestion lifecycle, chunking, SQLite/FTS storage, fusion, assessment, verification, QA flow, metrics, calibration, runner, API routes, CLI | **Unit-tested** with fakes and synthetic documents (see `docs/test report.md`). Behaviour with real models is unverified. |
| Benchmark vs generated corpus | **Checked offline** (`pkb eval validate`): every gold quote occurs verbatim, on the stated PDF page. Label quality has not been reviewed by a person. |
| Frontend types and pure logic | **Type-checked** with `tsc --noEmit` and **unit-tested** with `node --test`. |
| Frontend appearance | **Statically inspected only**: components were server-rendered to HTML with sample data and screenshotted in headless Edge at desktop and phone widths, light and dark. No page was run against the backend, and interactive behaviour (uploads, dialogs, polling, keyboard use, animations, the native `<dialog>`) is unexercised. |
| ChromaDB wrapper, Sentence Transformers embedder, cross-encoder reranker, Ollama client against a real server, MLflow tracker, PDF/DOCX extraction on real-world files | **Implemented, statically inspected only.** Tests skip when the library is absent; the protocol-level behaviour is covered with doubles. |
| Windows scripts, Docker files, GitHub Actions workflow | **Written, not executed.** |
| Real retrieval quality, answer quality, latency, memory use, ingestion speed | **Unmeasured.** No benchmark result exists. |

## Design limitations

* **Citation verification is lexical** (`docs/evidence checks.md`): it can remove a correct paraphrase and pass a distorting rewrite.
* **Evidence assessment is threshold-based** on relevance and term coverage. It is calibrated on a small dev set and may need re-calibration for a new collection or model.
* **No OCR.** Scanned PDFs are rejected with an explanation. Tables in PDFs are read as text and may lose structure; DOCX tables are flattened.
* **English-oriented.** The default embedding model, stop-word list, stemmer and the benchmark are English. Other languages will retrieve and verify worse.
* **Single user, no login.** The server must stay on localhost. One background worker ingests one document at a time.
* **Conflict detection relies on the language model** to notice a disagreement; the code only checks that two documents are cited. Conflicts that need numerical or temporal reasoning can be missed. Document dates are used only if you enter them (the tag button on a library card); they are not read from the files.
* **Large libraries.** Search uses ChromaDB and SQLite and was designed for a personal library (hundreds of documents), not tested at scale.
* **Deterministic does not mean identical.** Temperature 0 and a fixed seed reduce, but do not guarantee, identical model answers; use `--repeats` to measure.
* **The benchmark is small** (72 questions) and synthetic; results describe that corpus, not your documents. It was written by an AI assistant and needs human review before it supports any claim.
* **Run one process at a time against a data folder.** `pkb ingest` and `pkb check-index --repair` open the same SQLite and ChromaDB files as a running server; ChromaDB's persistent store is not safe for several processes. Stop the app first, or use the web interface. (`check-index --repair` is refused while documents are being processed.)
* **Interrupted ingestion can leave unused vectors** in ChromaDB (after a crash, or a failed clean-up). They are never returned (results are rebuilt from active SQLite passages) but can take slots in the vector search until `pkb check-index --repair` removes them.
* **Retrieval metrics use a lenient match**: a passage counts as covering a gold quote if it contains at least 60% of the quote's words, which can flatter near-topic passages. Treat recall and citation precision as upper-leaning figures.
* **Models load lazily without a lock**: a question and an ingestion arriving together on a cold start can each load the embedding model once (a temporary memory spike).
* **Hugging Face models are downloaded on first use**, which requires a network connection once.
* `docker/` is an optional extra and has never been built.
* No lockfile is shipped for Python or Node: versions are lower-bounded ranges, so a future major release may need adjustment. `npm install` creates `frontend/package-lock.json` on first run.

## Not provided by design

Multi-agent orchestration, microservices, Kubernetes, paid or hosted model APIs, user accounts, cloud sync, OCR and automatic
document classification.
