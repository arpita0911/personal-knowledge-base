"""Command line interface: serve the app, ingest/query from the terminal, maintain the index, run the evaluation harness."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pkb.config import Settings, load_settings
from pkb.errors import PkbError
from pkb.logging_setup import setup_logging


def _services(settings: Settings, **kw):
    from pkb.services import build_services

    return build_services(settings, **kw)


def _fmt_metric(metrics: dict, key: str) -> str:
    v = metrics[key]["value"]
    return "n/a" if v is None else f"{v:.2f}"


def cmd_serve(settings: Settings, args) -> int:
    import uvicorn

    from pkb.api.app import create_app

    svc = _services(settings)
    app = create_app(svc)
    ui = "serving the built UI at /" if (settings.static_dir / "index.html").is_file() else "no built UI found (run scripts\\build_frontend.ps1, or use the Vite dev server)"
    print(f"Personal Knowledge Base on http://{args.host or settings.host}:{args.port or settings.port}  ({ui})")
    uvicorn.run(app, host=args.host or settings.host, port=args.port or settings.port, log_level="info")
    return 0


def cmd_ingest(settings: Settings, args) -> int:
    svc = _services(settings, start_worker=False)
    code = 0
    for p in args.paths:
        path = Path(p)
        try:
            doc, ver = svc.ingestion.register_upload(path.name, path.read_bytes(), tags=args.tags.split(",") if args.tags else None)
        except OSError as exc:
            print(f"{path.name}: cannot read the file ({exc.strerror})")
            code = 1
            continue
        except PkbError as exc:
            print(f"{path.name}: {exc} {exc.hint}")
            code = 1
            continue
        ok = svc.ingestion.process(doc["id"], ver["version"])
        cur = svc.db.get_document(doc["id"])
        print(f"{path.name}: {cur['status']} ({cur['chunk_count']} chunks){'' if ok else ' - ' + (cur['last_error'] or '')}")
        code = code or (0 if ok else 1)
    return code


def cmd_query(settings: Settings, args) -> int:
    svc = _services(settings, start_worker=False)
    res = svc.qa.answer(args.question, args.arm or settings.arm, record=False)
    if args.json:
        print(json.dumps(res, indent=2, default=str))
    else:
        print(f"[{res['status'].upper()}] {res['answer']}")
        if res.get("conflict_note"):
            print(f"Conflict: {res['conflict_note']}")
        for c in res["citations"]:
            where = f"p.{c['page']}" if c["page"] else (c["heading"] or "")
            print(f"  [{c['n']}] {c['document_name']} {where}: {c['highlight']}")
        for w in res["warnings"]:
            print(f"  ! {w}")
        if res["error"]:
            print(f"  error [{res['error']['code']}]: {res['error']['message']} {res['error']['hint']}")
    return 0 if res["status"] != "error" else 1


def cmd_check_index(settings: Settings, args) -> int:
    svc = _services(settings, start_worker=False)
    report = svc.ingestion.check_index(repair=args.repair)
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] or args.repair else 1


def cmd_doctor(settings: Settings, args) -> int:
    svc = _services(settings, start_worker=False)
    h = svc.health()
    print(json.dumps(h, indent=2))
    ok = h["ollama"].get("reachable") and h["ollama"].get("model_present") and h["embedding"]["library_installed"] and h["vector_store"]["library_installed"]
    print("READY" if ok else "NOT READY - see docs/troubleshooting.md")
    return 0 if ok else 1


def cmd_eval(settings: Settings, args) -> int:
    from pkb.evaluation import corpus as corp
    from pkb.evaluation import runner
    from pkb.evaluation.benchmark import category_counts, load_benchmark

    eval_dir = settings.eval_dir
    bm_path = Path(args.benchmark) if args.benchmark else eval_dir / "benchmark.yaml"
    src_dir = Path(args.corpus_src) if args.corpus_src else eval_dir / "corpus_src"
    out_dir = settings.eval_corpus_dir
    bm = load_benchmark(bm_path)

    if args.action == "validate":  # offline: needs pypdf and python-docx, no models
        entries = corp.build_corpus(src_dir, out_dir)
        problems = runner.validate(bm, entries)
        print(f"{len(bm.questions)} questions {category_counts(bm)}; corpus {corp.corpus_fingerprint(entries)} ({len(entries)} documents)")
        for p in problems:
            print("PROBLEM:", p)
        print("benchmark is consistent with the corpus" if not problems else f"{len(problems)} problem(s)")
        return 1 if problems else 0

    entries = corp.build_corpus(src_dir, out_dir)
    if args.action == "build-corpus":
        print(f"built {len(entries)} documents in {out_dir}")
        return 0

    svc = runner.build_eval_services(settings)
    try:
        if args.action == "ingest":
            if args.rebuild:
                for d in svc.db.list_documents():
                    svc.ingestion.delete_document(d["id"])
            report = runner.ingest_corpus(svc, entries)
            (svc.settings.data_dir).mkdir(parents=True, exist_ok=True)
            (svc.settings.data_dir / "ingestion_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
            print(f"ingested; {report['failed']} failed; {report['total_seconds']}s total")
            return 1 if report["failed"] else 0
        names = runner.require_indexed(svc, entries)
        if args.action == "calibrate":
            th = runner.calibrate(svc, bm, names, split="dev", save_to=settings.calibration_path, min_keep=args.min_keep)
            print(json.dumps({"t_low": th.t_low, "t_high": th.t_high, "c_low": th.c_low, "c_high": th.c_high, "calibrated": th.calibrated, "info": th.info}, indent=2))
            print(f"saved to {settings.calibration_path}")
            return 0
        if args.action == "run":
            from pkb.evaluation.tracking import Tracker

            arms = [a.strip().upper() for a in args.arms.split(",") if a.strip()]
            report_path = svc.settings.data_dir / "ingestion_report.json"
            report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.is_file() else None
            summary = runner.run_experiment(settings, svc, bm, entries, arms=arms, split=args.split, repeats=args.repeats or settings.eval_repeats,
                                            label=args.label, use_judge=args.judge, only=args.only, bm_path=bm_path, ingestion_report=report,
                                            run_id=args.run_id, tracker=Tracker(settings.mlflow_uri, settings.mlflow_experiment, settings.data_dir / "mlartifacts"))
            print(f"run {summary['run_id']} complete: {settings.eval_runs_dir / summary['run_id']}")
            for arm, a in summary["arms"].items():
                m = a["metrics"]
                print(f"  {arm}: correctness {_fmt_metric(m, 'correctness')}  recall@5 {_fmt_metric(m, 'recall@5')}  "
                      f"citation precision {_fmt_metric(m, 'citation_precision')}  abstention recall {_fmt_metric(m, 'abstention_recall')}")
            return 0
    finally:
        svc.close()
    return 2


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="pkb", description="Personal Knowledge Base: evidence-aware RAG over your documents")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("serve", help="start the web app (API + UI)")
    s.add_argument("--host")
    s.add_argument("--port", type=int)
    s.set_defaults(func=cmd_serve)

    i = sub.add_parser("ingest", help="add documents from the terminal")
    i.add_argument("paths", nargs="+")
    i.add_argument("--tags")
    i.set_defaults(func=cmd_ingest)

    q = sub.add_parser("query", help="ask one question from the terminal")
    q.add_argument("question")
    q.add_argument("--arm", choices=["A0", "A1", "A2", "A3"])
    q.add_argument("--json", action="store_true")
    q.set_defaults(func=cmd_query)

    c = sub.add_parser("check-index", help="compare SQLite, full-text and vector indexes; --repair removes orphans")
    c.add_argument("--repair", action="store_true")
    c.set_defaults(func=cmd_check_index)

    sub.add_parser("doctor", help="check Ollama, models and libraries").set_defaults(func=cmd_doctor)

    e = sub.add_parser("eval", help="evaluation harness")
    e.add_argument("action", choices=["validate", "build-corpus", "ingest", "calibrate", "run"])
    e.add_argument("--arms", default="A0,A1,A2,A3")
    e.add_argument("--split", choices=["dev", "test", "all"], default="test")
    e.add_argument("--repeats", type=int)
    e.add_argument("--label")
    e.add_argument("--judge", action="store_true", help="also run the supplementary local-LLM judge")
    e.add_argument("--only", help="comma-separated question ids")
    e.add_argument("--run-id")
    e.add_argument("--benchmark")
    e.add_argument("--corpus-src")
    e.add_argument("--rebuild", action="store_true", help="ingest: delete the evaluation library first")
    e.add_argument("--min-keep", type=float, default=0.9, help="calibrate: minimum share of answerable dev questions that must stay answered")
    e.set_defaults(func=cmd_eval)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        settings = load_settings()
        setup_logging(settings.log_dir, settings.log_level, console=args.cmd not in ("query",))
        return args.func(settings, args)
    except PkbError as exc:
        print(f"error [{exc.code}]: {exc}" + (f"\nhint: {exc.hint}" if exc.hint else ""), file=sys.stderr)
        return 2
