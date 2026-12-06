"""All prompt text (versioned) and JSON schemas for the answer generator and the optional evaluation judge."""

from __future__ import annotations

from typing import Any

from pkb.models import Passage

PROMPT_VERSION = "answer-v2"
JUDGE_VERSION = "judge-v1"

ANSWER_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["answered", "insufficient", "conflict"]},
        "answer": {"type": "string"},
        "conflict": {"anyOf": [{"type": "string"}, {"type": "null"}]},
    },
    "required": ["status", "answer", "conflict"],
    "additionalProperties": False,
}

SYSTEM_PROMPT = """You answer questions about the user's own documents using ONLY the numbered passages provided below.

Rules:
1. Every factual sentence of your answer must end with the number(s) of the passage(s) that support it, written like [S1] or [S2][S3]. Use only passage numbers that exist.
2. Use no outside knowledge. Do not write file names, page numbers or quotations in your answer; the program shows the sources. The file name and page in each passage's header are there only to help you tell documents and pages apart (for example which semester or year a document covers). Passages marked with the same document label (D1, D2, ...) come from the same document; you may say "one document" / "another document".
3. If the passages do not contain the information needed to answer, set status to "insufficient", say briefly what is missing, and do not guess.
4. If passages from different documents give conflicting information about the same question (different values, or an older and a newer statement), set status to "conflict", state each version with its own citation, and describe the disagreement in "conflict". If a document date is shown, say which source is newer.
5. Otherwise set status to "answered". Be concise: one to four sentences unless the question needs more.

Return JSON: {"status": "answered" | "insufficient" | "conflict", "answer": string, "conflict": string or null}."""

WEAK_EVIDENCE_NOTE = (
    "\nNote: the retrieved evidence may be incomplete for this question. Answer only the part the passages support and "
    "state clearly which part of the question they do not cover."
)


def document_labels(passages: list[Passage]) -> dict[str, str]:
    labels: dict[str, str] = {}
    for p in passages:
        labels.setdefault(p.document_id, f"D{len(labels) + 1}")
    return labels


def format_context(passages: list[Passage]) -> str:
    labels = document_labels(passages)
    blocks = []
    for i, p in enumerate(passages, start=1):
        meta = [f"document {labels[p.document_id]}, file '{p.document_name}'"]
        if p.page:
            meta.append(f"page {p.page}")
        if p.doc_date:
            meta.append(f"dated {p.doc_date}")
        if p.heading:
            meta.append(f"section: {p.heading}")
        blocks.append(f"[S{i}] ({'; '.join(meta)})\n{p.text}")
    return "\n\n".join(blocks)


def build_messages(question: str, passages: list[Passage], *, weak: bool = False) -> list[dict[str, str]]:
    system = SYSTEM_PROMPT + (WEAK_EVIDENCE_NOTE if weak else "")
    user = f"Passages:\n\n{format_context(passages)}\n\nQuestion: {question}"
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


# ---- supplementary LLM judge (evaluation only; never used to answer users) -------------------------------------------
JUDGE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "faithful": {"type": "boolean"},
        "relevant": {"type": "boolean"},
        "unsupported_claims": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["faithful", "relevant", "unsupported_claims"],
    "additionalProperties": False,
}

JUDGE_SYSTEM = """You are a strict evaluator of retrieval-augmented answers. You are given a question, retrieved passages and an answer.
- "faithful": true only if EVERY claim in the answer is supported by the passages (ignore citation markers like [1]).
- "relevant": true only if the answer addresses the question that was asked.
- "unsupported_claims": list each claim that the passages do not support (empty if none).
Return JSON {"faithful": boolean, "relevant": boolean, "unsupported_claims": [string]}."""


def build_judge_messages(question: str, passages: list[str], answer: str) -> list[dict[str, str]]:
    ctx = "\n\n".join(f"Passage {i}: {t}" for i, t in enumerate(passages, start=1))
    return [{"role": "system", "content": JUDGE_SYSTEM},
            {"role": "user", "content": f"Question: {question}\n\n{ctx}\n\nAnswer: {answer}"}]
