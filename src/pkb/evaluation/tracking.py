"""MLflow experiment tracking, optional and proportional: one MLflow run per evaluation arm records model/embedding/chunking/
retrieval/prompt parameters, metrics and artifacts. If mlflow is not installed (or logging fails) the evaluation still completes
and the JSON summaries (the source for the UI) are written regardless."""

from __future__ import annotations

import logging
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

log = logging.getLogger(__name__)
MAX_PARAM_LEN = 480


def flatten(d: dict[str, Any], prefix: str = "") -> dict[str, str]:
    """Nested dict -> flat {"a.b": "value"} with values shortened to MLflow's parameter limit."""
    out: dict[str, str] = {}
    for k, v in d.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(flatten(v, key + "."))
        else:
            out[key] = str(v)[:MAX_PARAM_LEN]
    return out


def flat_metrics(metrics: dict[str, Any]) -> dict[str, float]:
    """Metric objects ({"value": x, ...}) -> {name: x}, skipping undefined values and sanitising names."""
    out: dict[str, float] = {}
    for name, m in metrics.items():
        v = m.get("value") if isinstance(m, dict) else m
        if isinstance(v, (int, float)):
            out[name.replace("@", "_at_")] = float(v)
    return out


class Tracker:
    def __init__(self, tracking_uri: str, experiment: str, artifact_dir: Path | None = None):
        self.uri, self.experiment = tracking_uri, experiment
        self.available = False
        self.error: str | None = None
        self._mlflow = None
        try:
            import mlflow

            mlflow.set_tracking_uri(tracking_uri)
            if artifact_dir is not None and mlflow.get_experiment_by_name(experiment) is None:
                artifact_dir.mkdir(parents=True, exist_ok=True)
                mlflow.create_experiment(experiment, artifact_location=artifact_dir.resolve().as_uri())
            mlflow.set_experiment(experiment)
            self._mlflow, self.available = mlflow, True
        except ImportError:
            self.error = "mlflow is not installed; experiments are saved as JSON only"
        except Exception as exc:  # a broken tracking store must not break the evaluation
            self.error = f"MLflow unavailable ({type(exc).__name__}: {exc}); experiments are saved as JSON only"
            log.warning(self.error)

    @contextmanager
    def run(self, name: str, params: dict[str, Any], tags: dict[str, str] | None = None) -> Iterator["Tracker"]:
        if not self.available:
            yield self
            return
        try:
            ctx = self._mlflow.start_run(run_name=name)
            ctx.__enter__()
        except Exception as exc:
            log.warning("could not start an MLflow run: %s", exc)
            yield self
            return
        try:
            self._safe(lambda: self._mlflow.log_params(flatten(params)))
            self._safe(lambda: self._mlflow.set_tags(tags or {}))
            yield self
        finally:
            self._safe(lambda: ctx.__exit__(None, None, None))

    def log_metrics(self, metrics: dict[str, Any]) -> None:
        if self.available:
            self._safe(lambda: self._mlflow.log_metrics(flat_metrics(metrics)))

    def log_artifact(self, path: Path) -> None:
        if self.available and path.is_file():
            self._safe(lambda: self._mlflow.log_artifact(str(path)))

    @staticmethod
    def _safe(fn) -> None:
        try:
            fn()
        except Exception as exc:
            log.warning("MLflow logging failed: %s", exc)
