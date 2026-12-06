"""Grounded answer generation: build the prompt from retrieved passages, call the LLM with the answer schema, validate."""

from __future__ import annotations

from dataclasses import dataclass

from pkb import prompts
from pkb.errors import LLMBadResponse
from pkb.llm import LLM
from pkb.models import Passage

STATUSES = ("answered", "insufficient", "conflict")


@dataclass
class GeneratedAnswer:
    status: str
    answer: str
    conflict: str | None
    raw: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    seconds: float = 0.0


def generate(llm: LLM, question: str, passages: list[Passage], *, weak: bool = False) -> GeneratedAnswer:
    result = llm.chat_json(prompts.build_messages(question, passages, weak=weak), prompts.ANSWER_SCHEMA)
    data = result.data
    if not isinstance(data, dict) or data.get("status") not in STATUSES or not isinstance(data.get("answer"), str):
        raise LLMBadResponse("The model's answer did not match the expected format.")
    conflict = data.get("conflict")
    return GeneratedAnswer(status=data["status"], answer=data["answer"].strip(), conflict=conflict.strip() if isinstance(conflict, str) and conflict.strip() else None,
                           raw=result.raw, prompt_tokens=result.prompt_tokens, completion_tokens=result.completion_tokens, seconds=result.seconds)
