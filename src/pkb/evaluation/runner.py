"""Evaluation harness: build corpus -> ingest (timed) -> calibrate (dev) -> run arms A0-A3 -> metrics -> JSON summaries + MLflow.

The evaluation uses its OWN library (data/eval_library) so personal documents never mix with the benchmark corpus. Model,
documents, questions and generation settings are identical across arms; the arms differ only in retrieval/verification
components (see pkb.qa.ARM_SPECS). Temperature 0 is not assumed deterministic: use --repeats to measure agreement."""

from __future__ import annotations

import dataclasses
import json
import platform
import sys
import time
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path
from typing import Any, Callable

from pkb import assessment, prompts, verification
from pkb.config import Settings
from pkb.errors import ConfigError
from pkb.evaluation import metrics as M
from pkb.evaluation import runs
from pkb.evaluation.benchmark import Benchmark, file_sha256, validate_benchmark
from pkb.evaluation.calibrate import DevPoint, fit_thresholds
from pkb.evaluation.corpus import corpus_fingerprint
from pkb.evaluation.judge import aggregate_judgements, judge_answer
from pkb.evaluation.resources import ResourceSampler
from pkb.evaluation.tracking import Tracker
from pkb.ingestion.extractors import extract, file_type_for
from pkb.qa import ARM_SPECS
from pkb.services import Services, build_services

_PACKAGES = ["fastapi", "chromadb", "sentence-transformers", "mlflow", "numpy", "pypdf", "python-docx", "torch", "psutil"]
RETRIEVAL_EVAL_K = 10


def eval_settings(settings: Settings) -> Settings:
    """Settings whose data directory is the isolated evaluation library."""
    return dataclasses.replace(settings, data_dir=settings.data_dir / "eval_library")


def build_eval_services(settings: Settings, **kw: Any) -> Services:
    return build_services(eval_settings(settings), start_worker=False, calibration_path=settings.calibration_path, **kw)


def package_versions() -> dict[str, str | None]:
    out: dict[str, str | None] = {}
    for p in _PACKAGES:
        try:
            out[p] = metadata.version(p)
        except metadata.PackageNotFoundError:
            out[p] = None
    return out


# ---- corpus ----------------------------------------------------------------------------------------------------------
def extract_corpus_text(entries: list[dict[str, Any]]) -> dict[str, list[tuple[int | None, str]]]:
    """(page, text) sections of every built corpus file, via the same extractors the application uses."""
    out = {}
    for e in entries:
        p = Path(e["path"])
        doc = extract(p, file_type_for(p.name))
        out[e["file"]] = [(s.page, s.text) for s in doc.sections]
    return out


def validate(bm: Benchmark, entries: list[dict[str, Any]]) -> list[str]:
    return validate_benchmark(bm, extract_corpus_text(entries))


def ingest_corpus(svc: Services, entries: list[dict[str, Any]], progress: Callable[[str], None] = print) -> dict[str, Any]:
    """Upload and process every corpus document synchronously; record per-document ingestion time. Returns the report."""
    per_doc, t_all = [], time.perf_counter()
    existing = {d["name"]: d for d in svc.db.list_documents()}
    for e in entries:
        if e["file"] in existing and existing[e["file"]]["status"] == "indexed":
            progress(f"skip {e['file']} (already indexed)")
            d = existing[e["file"]]
            v = svc.db.get_version(d["id"], d["active_version"])
            per_doc.append({"file": e["file"], "status": "indexed", "seconds": v["ingestion_seconds"], "chunks": d["chunk_count"], "reused": True})
            continue
        data = Path(e["path"]).read_bytes()
        doc, ver = svc.ingestion.register_upload(e["file"], data, doc_date=e.get("doc_date"), tags=e.get("tags") or [])
        t = time.perf_counter()
        ok = svc.ingestion.process(doc["id"], ver["version"])
        cur = svc.db.get_document(doc["id"])
        per_doc.append({"file": e["file"], "status": cur["status"], "seconds": round(time.perf_counter() - t, 3), "chunks": cur["chunk_count"],
                        "error": cur["last_error"], "reused": False})
        progress(f"{'ok  ' if ok else 'FAIL'} {e['file']}: {per_doc[-1]['chunks']} chunks in {per_doc[-1]['seconds']}s")
    failed = [d for d in per_doc if d["status"] != "indexed"]
    secs = [d["seconds"] for d in per_doc if d["seconds"] is not None and not d["reused"]]
    return {"documents": per_doc, "failed": len(failed), "total_seconds": round(time.perf_counter() - t_all, 2),
            "mean_seconds_per_document": round(sum(secs) / len(secs), 3) if secs else None, "fingerprint": svc.ingestion.fingerprint}


def docs_by_id(svc: Services) -> dict[str, str]:
    return {d["id"]: d["name"] for d in svc.db.list_documents()}


def require_indexed(svc: Services, entries: list[dict[str, Any]]) -> dict[str, str]:
    names = docs_by_id(svc)
    present = {d["name"]: d for d in svc.db.list_documents()}
    missing = [e["file"] for e in entries if e["file"] not in present or present[e["file"]]["status"] != "indexed"]
    if missing:
        raise ConfigError(f"The evaluation library is missing documents: {missing}. Run `python -m pkb eval ingest` first.")
    stale = [n for n, d in present.items() if svc.ingestion.is_stale(d)]
    if stale:
        raise ConfigError(f"Documents indexed with a different configuration: {stale}. Run `python -m pkb eval ingest --rebuild`.")
    return names


# ---- retrieval + calibration -------------------------------------------------------------------------------------------
def _retrieve_dicts(svc: Services, query: str, arm: str, k: int) -> list[dict[str, Any]]:
    spec = ARM_SPECS[arm]
    ret = svc.retriever.retrieve(query, mode=spec.mode, rerank=spec.rerank and svc.retriever.reranker is not None, final_k=k)
    return [{"document_id": p.document_id, "excerpt": p.text, "chunk_id": p.chunk_id, "passage": p} for p in ret.passages]


def calibrate(svc: Services, bm: Benchmark, names: dict[str, str], *, split: str = "dev", save_to: Path | None = None,
              min_keep: float = 0.9) -> assessment.Thresholds:
    points = []
    for q in bm.select(split):
        passages = _retrieve_dicts(svc, q.question, "A3", svc.settings.final_top_k)
        f = assessment.features(q.question, [p["passage"] for p in passages])
        positive = q.answerable and any(any(row) for row in M.span_hits(passages, q.spans, names))
        points.append(DevPoint(q.id, f["relevance"], f["coverage"], positive))
    info = {"split": split, "reranker": svc.reranker.name if svc.reranker else None, "embedder": svc.embedder.fingerprint,
            "n_questions": len(points)}
    th = fit_thresholds(points, min_keep=min_keep, info=info)
    if save_to is not None:
        th.save(save_to)
    return th


# ---- experiment ---------------------------------------------------------------------------------------------------------
def _environment(main: Settings, svc: Services, bm_path: Path | None, entries: list[dict[str, Any]], th: assessment.Thresholds) -> dict[str, Any]:
    return {
        "python": sys.version.split()[0], "platform": platform.platform(), "packages": package_versions(), "llm": svc.llm.runtime_info(),
        "generation_options": main.generation_options(), "settings": svc.public_settings(), "corpus_fingerprint": corpus_fingerprint(entries),
        "benchmark_sha256": file_sha256(bm_path) if bm_path else None, "index_fingerprint": svc.ingestion.fingerprint,
        "reranker": svc.reranker.name if svc.reranker else None, "embedder": svc.embedder.fingerprint,
        "thresholds": {"calibrated": th.calibrated, "values": {k: getattr(th, k) for k in ("t_low", "t_high", "c_low", "c_high")}, "info": th.info},
        "versions": {"prompt": prompts.PROMPT_VERSION, "judge": prompts.JUDGE_VERSION, "assessor": assessment.ASSESSOR_VERSION,
                     "verifier": verification.VERIFIER_VERSION},
    }


def run_experiment(main: Settings, svc: Services, bm: Benchmark, entries: list[dict[str, Any]], *, arms: list[str], split: str = "test",
                   repeats: int = 1, label: str | None = None, use_judge: bool = False, only: str | None = None, bm_path: Path | None = None,
                   ingestion_report: dict[str, Any] | None = None, tracker: Tracker | None = None, run_id: str | None = None,
                   progress: Callable[[str], None] = print) -> dict[str, Any]:
    if any(a not in ARM_SPECS for a in arms):
        raise ConfigError("arms must be a subset of A0, A1, A2, A3")
    questions = bm.select(split, only)
    if not questions:
        raise ConfigError("no benchmark questions selected")
    names = require_indexed(svc, entries)
    th = svc.thresholds()
    run_id = run_id or f"exp-{datetime.now(timezone.utc):%Y%m%d-%H%M%S}"
    out_dir = main.eval_runs_dir / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    results_path = out_dir / "results.jsonl"
    done: dict[str, dict[str, Any]] = {}
    if results_path.is_file():  # resume an interrupted run
        good: list[str] = []
        for line in results_path.read_text(encoding="utf-8").splitlines():
            try:
                rec = json.loads(line)
                done[f"{rec['arm']}|{rec['rep']}|{rec['qid']}"] = rec
                good.append(line)
            except (ValueError, KeyError):  # a run killed mid-write leaves a partial last line; drop it so appending stays valid
                continue
        results_path.write_text("".join(ln + "\n" for ln in good), encoding="utf-8")
    env = _environment(main, svc, bm_path, entries, th)
    config = {"llm": env["llm"], "embedder": env["embedder"], "reranker": env["reranker"], "settings": env["settings"],
              "thresholds": env["thresholds"], "versions": env["versions"], "generation_options": env["generation_options"]}
    tracker = tracker or Tracker(main.mlflow_uri, main.mlflow_experiment, main.data_dir / "mlartifacts")

    progress("warm-up call (excluded from the measurements)")
    try:
        svc.qa.answer(questions[0].question, "A0", record=False)
    except Exception:  # noqa: BLE001 - a warm-up failure will resurface as measured failures
        pass

    arm_summaries: dict[str, Any] = {}
    sampler = ResourceSampler()
    t_start = time.perf_counter()
    with sampler:
        for arm in arms:
            records: list[dict[str, Any]] = []
            params = {"arm": arm, "split": split, "repeats": repeats, "n_questions": len(questions), **config}
            with tracker.run(f"{run_id}-{arm}", params, {"run_id": run_id, "arm": arm}):
                for q in questions:
                    retr = None
                    for rep in range(repeats):
                        key = f"{arm}|{rep}|{q.id}"
                        if key in done:
                            records.append(done[key])
                            continue
                        if q.answerable and rep == 0:
                            passages = _retrieve_dicts(svc, q.question, arm, RETRIEVAL_EVAL_K)
                            retr = M.retrieval_metrics(passages, q.spans, names)
                        res = svc.qa.answer(q.question, arm, record=False)
                        rec = M.score_question(q, res, retr if rep == 0 else None, names)
                        rec.update(arm=arm, rep=rep)
                        if use_judge and q.answerable and res["status"] in ("answered", "conflict"):
                            j = judge_answer(svc.llm, q.question, [p["excerpt"] for p in res["retrieved"]], res["answer"])
                            rec["judge"] = j
                        records.append(rec)
                        with results_path.open("a", encoding="utf-8") as fh:
                            fh.write(json.dumps(rec, default=str) + "\n")
                        progress(f"{arm} {q.id} rep{rep}: {rec['status']}{' OK' if rec['correct'] else ''}")
                agg = M.aggregate(records)
                if repeats > 1:
                    agg["metrics"]["reproducibility"] = M.reproducibility({f"{r['rep']}|{r['qid']}": r for r in records})
                if use_judge:
                    agg["metrics"].update(aggregate_judgements([r.get("judge") for r in records if r["answerable"] and "judge" in r]))
                arm_summaries[arm] = agg
                tracker.log_metrics(agg["metrics"])
                tracker.log_artifact(results_path)
    summary = {
        "run_id": run_id, "label": label, "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "split": split, "repeats": repeats,
        "n_questions": len(questions), "complete": True, "config": config, "environment": env, "arms": arm_summaries,
        "ingestion": ingestion_report, "resources": sampler.summary(), "duration_seconds": round(time.perf_counter() - t_start, 1),
        "mlflow": {"available": tracker.available, "uri": main.mlflow_uri if tracker.available else None, "note": tracker.error},
        "notes": "Temperature 0 is not assumed deterministic. All metrics are deterministic proxies; see docs/evaluation.md for definitions.",
    }
    runs.write_summary(main.eval_runs_dir, summary)
    return summary
