"""Question answering service: retrieval -> (rerank) -> (evidence assessment) -> generation -> (citation verification).

The four evaluation arms are feature flags over ONE code path, so the experiments differ only in the components under test:
  A0 dense retrieval + generation          A1 hybrid retrieval + generation
  A2 hybrid + reranking + generation       A3 = A2 + evidence assessment + citation verification (the product default)"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any, Callable, Sequence

from pkb import assessment, generation, prompts, verification
from pkb.assessment import Thresholds
from pkb.db import Database
from pkb.errors import LLMError, PkbError
from pkb.llm import LLM
from pkb.models import Passage
from pkb.retrieval import Retriever

log = logging.getLogger(__name__)

INSUFFICIENT_MESSAGE = "I couldn't find enough evidence in your library to answer this reliably."
EMPTY_LIBRARY_MESSAGE = "Your library has no indexed documents yet. Upload a document first."
UNGROUNDED_MESSAGE = "I could not ground an answer in the retrieved passages, so I am not giving one."


@dataclass(frozen=True)
class ArmSpec:
    mode: str  # dense | hybrid
    rerank: bool
    assess: bool
    verify: bool


ARM_SPECS = {
    "A0": ArmSpec("dense", False, False, False),
    "A1": ArmSpec("hybrid", False, False, False),
    "A2": ArmSpec("hybrid", True, False, False),
    "A3": ArmSpec("hybrid", True, True, True),
}


class QAService:
    def __init__(self, db: Database, retriever: Retriever, llm: LLM, *, final_k: int = 6, support_min: float = 0.6,
                 thresholds: Callable[[], Thresholds] | None = None, models: dict[str, Any] | None = None):
        self.db, self.retriever, self.llm = db, retriever, llm
        self.final_k, self.support_min = final_k, support_min
        self._thresholds = thresholds or (lambda: Thresholds())
        self.models = models or {}

    # ---- public --------------------------------------------------------------------------------------------------
    def answer(self, question: str, arm: str = "A3", *, document_ids: Sequence[str] | None = None, collection_ids: Sequence[str] | None = None,
               final_k: int | None = None, record: bool = True) -> dict[str, Any]:
        spec = ARM_SPECS[arm]
        t0 = time.perf_counter()
        res: dict[str, Any] = {"question": question, "arm": arm, "status": "answered", "answer": "", "conflict_note": None, "citations": [],
                               "retrieved": [], "assessment": None, "verification": None, "warnings": [], "error": None,
                               "timings_ms": {}, "models": self.models, "versions": {"prompt": prompts.PROMPT_VERSION,
                               "assessor": assessment.ASSESSOR_VERSION, "verifier": verification.VERIFIER_VERSION}}
        passages: list[Passage] = []
        try:
            scope = None
            if document_ids or collection_ids:
                scope = self.db.searchable_document_ids(collection_ids=collection_ids, document_ids=document_ids)
            elif not self.db.searchable_document_ids():
                res.update(status="insufficient", answer=EMPTY_LIBRARY_MESSAGE)
                return self._finish(res, passages, t0, record)

            rerank = spec.rerank and self.retriever.reranker is not None
            if spec.rerank and not rerank:
                res["warnings"].append("The reranker is disabled in the settings; this run used hybrid retrieval without reranking.")
            ret = self.retriever.retrieve(question, mode=spec.mode, rerank=rerank, document_ids=scope, final_k=final_k or self.final_k)
            passages = ret.passages
            res["timings_ms"].update({f"retrieve_{k}": v for k, v in ret.timings_ms.items()})
            res["timings_ms"]["retrieve"] = round(sum(ret.timings_ms.values()), 3)
            res["retrieval"] = {"mode": spec.mode, "reranked": ret.reranked, "candidates": ret.candidates, "dropped_obsolete": ret.dropped_obsolete,
                                "rerank_skipped": ret.rerank_skipped, "named_documents": ret.named_documents}

            weak = False
            if spec.assess:
                t = time.perf_counter()
                th = self._thresholds()
                a = assessment.assess(question, passages, th)
                res["assessment"] = a.to_dict()
                res["timings_ms"]["assess"] = round((time.perf_counter() - t) * 1000, 3)
                if a.verdict == "insufficient":
                    res.update(status="insufficient", answer=INSUFFICIENT_MESSAGE)
                    return self._finish(res, passages, t0, record)
                weak = a.verdict == "weak"

            if not passages:
                res.update(status="insufficient", answer=INSUFFICIENT_MESSAGE)
                return self._finish(res, passages, t0, record)

            t = time.perf_counter()
            gen = generation.generate(self.llm, question, passages, weak=weak)
            res["timings_ms"]["generate"] = round((time.perf_counter() - t) * 1000, 3)
            res["generation"] = {"prompt_tokens": gen.prompt_tokens, "completion_tokens": gen.completion_tokens, "model_status": gen.status}
            self._apply_generation(res, gen, passages, spec)
        except LLMError as exc:
            res.update(status="error", error={"code": exc.code, "message": str(exc), "hint": exc.hint})
            log.warning("generation failed: %s", exc)
        except PkbError as exc:
            res.update(status="error", error={"code": exc.code, "message": str(exc), "hint": exc.hint})
            log.warning("query failed: %s", exc)
        return self._finish(res, passages, t0, record)

    # ---- internals -----------------------------------------------------------------------------------------------
    def _apply_generation(self, res: dict[str, Any], gen: generation.GeneratedAnswer, passages: list[Passage], spec: ArmSpec) -> None:
        t = time.perf_counter()
        ver = verification.verify_answer(gen.answer, passages, support_min=self.support_min, enforce=spec.verify)
        res["timings_ms"]["verify"] = round((time.perf_counter() - t) * 1000, 3)
        res["verification"] = ver.stats | {"removed_sentences": ver.removed}
        res["citations"] = [c.to_dict() for c in ver.citations]

        if gen.status == "insufficient":
            res["status"] = "insufficient"
            res["answer"] = INSUFFICIENT_MESSAGE if spec.verify else (gen.answer or INSUFFICIENT_MESSAGE)
            res["citations"] = [] if spec.verify else res["citations"]
            return
        text = ver.text
        if spec.verify and not text.strip():
            res.update(status="insufficient", answer=UNGROUNDED_MESSAGE, citations=[])
            res["warnings"].append("Every sentence of the model's answer failed citation verification and was removed.")
            return
        res["answer"] = text if spec.verify else (text or gen.answer)
        res["status"] = "answered"
        if spec.verify and ver.stats["auto_cited"]:
            res["warnings"].append(f"{ver.stats['auto_cited']} sentence(s) had no citation from the model; the passage that contains their words was attached.")
        if spec.verify and ver.stats["removed"]:
            res["warnings"].append(f"{ver.stats['removed']} sentence(s) of the model's answer were removed because their citations did not support them.")
        if gen.status == "conflict":
            if spec.verify and not verification.conflict_is_grounded(ver.citations):
                res["warnings"].append("The model reported a conflict, but its citations do not span two documents, so it was not shown as one.")
            else:
                res["status"] = "conflict"
                res["conflict_note"] = (verification.verify_note(gen.conflict, passages, support_min=self.support_min) if spec.verify else gen.conflict)
                if spec.verify and not res["conflict_note"]:
                    res["conflict_note"] = "The sources disagree; compare the cited passages below."

    def _finish(self, res: dict[str, Any], passages: list[Passage], t0: float, record: bool) -> dict[str, Any]:
        cited = {c["chunk_id"] for c in res["citations"]}
        res["retrieved"] = [{"rank": i, "chunk_id": p.chunk_id, "document_id": p.document_id, "document_name": p.document_name, "version": p.version,
                             "page": p.page, "heading": p.heading, "excerpt": p.text, "scores": {k: round(v, 5) for k, v in p.scores.items()},
                             "cited": p.chunk_id in cited, "doc_date": p.doc_date} for i, p in enumerate(passages, start=1)]
        res["timings_ms"]["total"] = round((time.perf_counter() - t0) * 1000, 3)
        if record:
            try:
                res["id"] = self.db.add_query(question=res["question"], arm=res["arm"], status=res["status"], answer=res["answer"], response=res,
                                              total_ms=res["timings_ms"]["total"])
            except Exception:  # history is a convenience; never fail an answer because of it
                log.exception("could not record query history")
        return res
