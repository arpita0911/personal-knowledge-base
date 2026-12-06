"""Storage of evaluation run summaries as plain JSON files, so the UI (and anyone) can read results without MLflow.

Layout: <data>/eval_runs/<run_id>/summary.json  (+ results.jsonl written by the runner)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from pkb.errors import NotFound

HEADLINE_KEYS = ("recall@5", "mrr", "correctness", "faithfulness", "citation_precision", "unsupported_rate", "abstention_recall", "latency_total_p50_ms")


def _safe(run_id: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9._-]{1,80}", run_id):
        raise NotFound("Unknown evaluation run.")
    return run_id


def run_dir(root: Path, run_id: str) -> Path:
    return root / _safe(run_id)


def write_summary(root: Path, summary: dict[str, Any]) -> Path:
    d = run_dir(root, summary["run_id"])
    d.mkdir(parents=True, exist_ok=True)
    (d / "summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    return d


def load_run(root: Path, run_id: str) -> dict[str, Any]:
    p = run_dir(root, run_id) / "summary.json"
    if not p.is_file():
        raise NotFound(f"Evaluation run {run_id} not found.")
    return json.loads(p.read_text(encoding="utf-8"))


def list_runs(root: Path) -> list[dict[str, Any]]:
    out = []
    if not root.is_dir():
        return out
    for d in sorted(root.iterdir(), reverse=True):
        p = d / "summary.json"
        if not p.is_file():
            continue
        try:
            s = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        out.append({"run_id": s.get("run_id", d.name), "created_utc": s.get("created_utc"), "label": s.get("label"), "split": s.get("split"),
                    "n_questions": s.get("n_questions"), "repeats": s.get("repeats"), "arms": list((s.get("arms") or {}).keys()),
                    "llm": (s.get("config") or {}).get("llm", {}).get("model"), "complete": s.get("complete", True)})
    return out
