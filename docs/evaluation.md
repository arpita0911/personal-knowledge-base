# Evaluation harness

The harness lives in `src/pkb/evaluation/` and is run from the command line. It is separate from the web app: the app only
*displays* finished runs (the **Experiments** page). It measures four configurations on the same labelled questions, with the same
model, documents and generation settings, so the only differences are the components under test.

| Arm | Retrieval | Reranker | Evidence assessment | Citation verification |
|---|---|---|---|---|
| **A0** | dense (embedding) only | no | no | counted, not enforced |
| **A1** | hybrid: dense + full-text (BM25), reciprocal rank fusion | no | no | counted |
| **A2** | hybrid | cross-encoder | no | counted |
| **A3** | hybrid | cross-encoder | yes | enforced |

## Honest status of this repository

* The harness, metrics and benchmark were written and **unit-tested with mocks** (a scripted fake language model, a hashing
  embedder, an in-memory vector store, and an "oracle" model that answers from the gold labels so the pipeline can be exercised
  end to end). No real model, embedding, Ollama request, ChromaDB index or MLflow run has been executed on the machine this code
  was written on. **No benchmark result exists yet.** Every number you will see comes from your own run.
* The benchmark (`eval/benchmark.yaml`, 72 questions) and the 14-document synthetic corpus (`eval/corpus_src/`) were written by
  the project's AI assistant, not by independent human annotators. `python -m pkb eval validate` proves mechanically that every
  gold quote occurs verbatim in the text the application extracts (and on the stated PDF page). It cannot prove that a question
  is well posed or that a reference answer is right. **Before relying on any result, have a person who did not write the
  questions read them** (procedure below). The facts are fictional, so a model cannot answer from memory.
* 72 questions (55 test, 17 dev) is small. The UI draws 95% Wilson intervals; when two arms' intervals overlap, treat a
  difference as possibly chance.

## Benchmark

| Category | Count | What it tests |
|---|---|---|
| single_fact | 14 | One fact in one passage |
| terminology | 10 | A defined term or acronym |
| multi_section | 8 | Facts spread over several sections of one document |
| cross_document | 10 | Facts that need two documents |
| comparison | 8 | Compare how two documents treat something |
| unanswerable | 12 | Plausible questions the documents do not answer (the system should decline) |
| conflict | 10 | Two documents, or two versions of one, disagree (the system should surface both) |

* Labels are **spans**: verbatim quotes (and, for PDFs, a page). They stay valid when chunking or embedding settings change.
* `keypoints` are groups of acceptable alternatives; an answer is correct if every group is satisfied.
* `split: dev` (17 questions) is for calibrating the evidence thresholds and for prompt work. Report results on `test`.
* The corpus is generated on your PC from plain-text sources into TXT, Markdown, DOCX and PDF files, so no binary documents are shipped.
* The harness uses its own library (`data/eval_library`); your personal documents never mix with the benchmark.

## Running it (on the target PC, after the setup in `docs/windows setup.md`)

```
.venv\Scripts\python.exe -m pkb eval validate        # offline: benchmark vs generated corpus, no models
.venv\Scripts\python.exe -m pkb eval build-corpus    # write the synthetic documents
.venv\Scripts\python.exe -m pkb eval ingest          # index them (timed; needs the embedding model)
.venv\Scripts\python.exe -m pkb eval calibrate       # fit evidence thresholds on the dev split
.venv\Scripts\python.exe -m pkb eval run --label first-run   # all four arms on the test split
```

Useful options: `--arms A0,A3`, `--split dev|test|all`, `--repeats 3` (measures answer agreement across repeats),
`--only SF01,CF01`, `--judge` (adds the supplementary local-model judge), `--run-id NAME` (resume an interrupted run).
`ingest --rebuild` deletes the evaluation library first. `calibrate --min-keep 0.9` sets how many answerable dev questions
must remain answered.

A run writes `data/eval_runs/<run_id>/summary.json` and `results.jsonl` (one record per arm, question and repeat), and, when
MLflow is installed, logs it to MLflow. Runs are resumable: records already in `results.jsonl` are not recomputed.

## Metrics

All metrics are computed per arm. Rates report the sample size and a Wilson interval.

| Metric | Definition |
|---|---|
| `recall@1/3/5/10`, `mrr`, `ndcg@10` | Over answerable questions with gold spans. A retrieved passage *covers* a span if it contains the quote or at least 60% of the quote's tokens. |
| `correctness` | Answerable questions whose answer contains every keypoint group. |
| `faithfulness`, `unsupported_rate` | Share of claim-like sentences supported (token containment at least 0.6, numbers present) by the union of the retrieved passages. A deterministic **proxy**, deliberately different from the verifier's measure. |
| `answers_with_unsupported` | Answers containing at least one unsupported claim. |
| `citation_precision` / `citation_recall` | Displayed citations that cover a gold span / gold spans that were cited. |
| `citation_validity` | `[S#]` markers in the raw model output that pointed at a passage that was provided. |
| `abstention_recall` / `abstention_precision` | Unanswerable questions declined / declines that were on unanswerable questions. |
| `false_abstention` | Answerable questions wrongly declined. |
| `hallucination_rate` | Unanswerable questions that received a substantive answer. |
| `conflict_handled` / `conflict_surfaced` | Conflict questions answered as a conflict citing both documents / whose answer states every competing value. |
| `answer_modified_rate` | Answered questions where the verifier removed at least one sentence (the price of enforcement). |
| `failure_rate` | Questions that ended in an error. |
| `latency_{retrieve,generate,total}_p50/p95_ms` | Per-stage latency percentiles. |
| `reproducibility` | With `--repeats` above 1: share of questions with identical status and answer across repeats. |
| ingestion and resources | Ingestion seconds (total and per document) and failures; peak process memory, CPU and (if `nvidia-smi` is present) GPU memory sampled during the run. |

Correctness and faithfulness are deterministic string measures, not human judgement. The optional judge (`--judge`) adds a
local-model faithfulness and relevance score as a supplementary signal and is never the sole basis for a claim. RAGAS-style
libraries are not used.

## MLflow

Each arm is logged as a run in the experiment `pkb-rag-evaluation` with parameters (model name and digest, embedding model,
reranker, chunking parameters, retrieval parameters, generation options, prompt, assessor and verifier versions, thresholds,
corpus and index fingerprints, platform) and all metrics, plus the per-question `results.jsonl` as an artifact. The default store is
`data/mlflow.db` (SQLite). Browse it on the target PC with `.venv\Scripts\python.exe -m mlflow ui --backend-store-uri sqlite:///data/mlflow.db`.
If MLflow is not installed or fails, the run still completes and the summary says it was not logged.

## Human verification procedure (recommended before reporting results)

1. Run `eval build-corpus`, open the generated files in `data/eval_corpus`.
2. For each question in `eval/benchmark.yaml`, check: the question is clear; the quote(s) really answer it; the reference answer and keypoints match; unanswerable questions are not secretly answered elsewhere; conflict questions truly conflict.
3. Fix labels, run `eval validate` again, then calibrate and run.
4. Record who verified which questions in your report.

## Reading the Experiments page

One row per metric, one bar per arm on a shared axis, a star on the best arm (omitted when all arms tie), a whisker for the 95%
interval, a table of correctness by question type, and the run's configuration. A run in the picker marked *(incomplete)* was
interrupted; resume it with the same `--run-id`.
