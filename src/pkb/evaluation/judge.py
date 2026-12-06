"""Supplementary LLM judge (local Qwen). Evaluation only: it never decides what users see, and it is reported next to, not instead
of, the deterministic metrics. This plays the role RAGAS-style faithfulness/relevance scores play in other projects, without
adding a dependency whose API changes between releases."""

from __future__ import annotations

from typing import Any, Sequence

from pkb import prompts
from pkb.errors import LLMError
from pkb.llm import LLM


def judge_answer(llm: LLM, question: str, passages: Sequence[str], answer: str) -> dict[str, Any] | None:
    """{"faithful": bool, "relevant": bool, "unsupported_claims": [...]} or None if the judge failed."""
    if not answer.strip():
        return None
    try:
        data = llm.chat_json(prompts.build_judge_messages(question, list(passages), answer), prompts.JUDGE_SCHEMA).data
    except LLMError:
        return None
    if not isinstance(data, dict) or not isinstance(data.get("faithful"), bool) or not isinstance(data.get("relevant"), bool):
        return None
    return {"faithful": data["faithful"], "relevant": data["relevant"], "unsupported_claims": [str(c) for c in data.get("unsupported_claims", [])][:5]}


def aggregate_judgements(judgements: Sequence[dict[str, Any] | None]) -> dict[str, Any]:
    from pkb.evaluation.metrics import rate

    ok = [j for j in judgements if j]
    return {"judge_faithful": rate(sum(j["faithful"] for j in ok), len(ok)), "judge_relevant": rate(sum(j["relevant"] for j in ok), len(ok)),
            "judge_failed": rate(len(judgements) - len(ok), len(judgements))}
