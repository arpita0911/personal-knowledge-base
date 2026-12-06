"""Background ingestion: one worker thread processes queued versions one at a time (embedding is CPU/GPU heavy, and a single
worker keeps the machine responsive). Job state lives in SQLite, so the UI just polls the document list."""

from __future__ import annotations

import logging
from concurrent.futures import Future, ThreadPoolExecutor

from pkb.ingestion.pipeline import IngestionService

log = logging.getLogger(__name__)


class IngestionManager:
    def __init__(self, service: IngestionService, *, workers: int = 1):
        self.service = service
        self._pool = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="pkb-ingest")
        self._futures: set[Future] = set()

    def submit(self, document_id: str, version: int) -> Future:
        fut = self._pool.submit(self._run, document_id, version)
        self._futures.add(fut)
        fut.add_done_callback(self._futures.discard)
        return fut

    def _run(self, document_id: str, version: int) -> bool:
        try:
            return self.service.process(document_id, version)
        except Exception:  # process() handles expected failures itself; this only guards the worker thread
            log.exception("unexpected ingestion error for %s v%s", document_id, version)
            return False

    def start(self) -> int:
        """Recover from an earlier crash: mark interrupted jobs failed and re-submit queued ones."""
        pending = self.service.recover_interrupted()
        for doc_id, ver in pending:
            self.submit(doc_id, ver)
        return len(pending)

    def wait_idle(self, timeout: float | None = None) -> None:
        for f in list(self._futures):
            f.result(timeout=timeout)

    def shutdown(self, *, wait: bool = False) -> None:
        self._pool.shutdown(wait=wait, cancel_futures=True)
