"""Best-effort resource sampling during an evaluation run: this process, Ollama processes and GPU memory (nvidia-smi).
Everything is optional: missing psutil or nvidia-smi just means those fields are absent."""

from __future__ import annotations

import shutil
import subprocess
import threading
from typing import Any


def _rss_mb(proc) -> float:
    try:
        return proc.memory_info().rss / (1024 * 1024)
    except Exception:
        return 0.0


def gpu_memory_mb() -> float | None:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None
    try:
        out = subprocess.run([exe, "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=3).stdout
        vals = [float(x) for x in out.strip().splitlines() if x.strip()]
        return max(vals) if vals else None
    except Exception:
        return None


class ResourceSampler:
    def __init__(self, interval: float = 1.0):
        self.interval = interval
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.samples: list[dict[str, float]] = []
        self._psutil = None
        try:
            import psutil

            self._psutil = psutil
        except ImportError:
            pass

    def sample_once(self) -> dict[str, float]:
        s: dict[str, float] = {}
        if self._psutil:
            me = self._psutil.Process()
            s["app_rss_mb"] = _rss_mb(me)
            ollama = [p for p in self._psutil.process_iter(["name"]) if "ollama" in (p.info.get("name") or "").lower()]
            if ollama:
                s["ollama_rss_mb"] = sum(_rss_mb(p) for p in ollama)
            s["system_cpu_percent"] = self._psutil.cpu_percent(interval=None)
        g = gpu_memory_mb()
        if g is not None:
            s["gpu_memory_mb"] = g
        return s

    def __enter__(self) -> "ResourceSampler":
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True, name="pkb-resources")
        self._thread.start()
        return self

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                self.samples.append(self.sample_once())
            except Exception:
                pass
            self._stop.wait(self.interval)

    def __exit__(self, *exc: Any) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=3)
        self.samples.append(self.sample_once())

    def summary(self) -> dict[str, Any]:
        out: dict[str, Any] = {"samples": len(self.samples), "psutil": self._psutil is not None}
        keys = {k for s in self.samples for k in s}
        for k in sorted(keys):
            vals = [s[k] for s in self.samples if k in s]
            out[k] = {"peak": round(max(vals), 1), "mean": round(sum(vals) / len(vals), 1)}
        return out
