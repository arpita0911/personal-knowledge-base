"""Shared fixtures. Everything is synthetic and in-process: hashing embedder, in-memory vector store, lexical reranker and a
scripted fake LLM. No model, no network, no ChromaDB, no GPU."""

from __future__ import annotations

import json

import pytest

from pkb.config import load_settings
from pkb.db import Database
from pkb.embeddings import HashingEmbedder
from pkb.llm import LLMResult
from pkb.rerank import LexicalReranker
from pkb.services import build_services
from pkb.vectorstore import InMemoryVectorStore


class FakeLLM:
    """Scripted model: returns queued JSON objects (or raises queued exceptions) and records every call."""

    model = "fake-llm"

    def __init__(self, *responses):
        self.queue = list(responses)
        self.calls: list[dict] = []

    def chat_json(self, messages, schema):
        self.calls.append({"messages": messages, "schema": schema})
        if not self.queue:
            raise AssertionError("FakeLLM exhausted")
        item = self.queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return LLMResult(data=item, raw=json.dumps(item), prompt_tokens=10, completion_tokens=5, seconds=0.01)

    def runtime_info(self):
        return {"model": "fake-llm", "ollama_version": "0", "model_digest": "d", "options": {}, "think": False}

    def health(self):
        return {"reachable": True, "model_present": True, "version": "0", "error": None}


def answer(text: str, status: str = "answered", conflict: str | None = None) -> dict:
    return {"status": status, "answer": text, "conflict": conflict}


@pytest.fixture
def settings(tmp_path):
    return load_settings(env={"PKB_DATA_DIR": str(tmp_path / "data"), "PKB_LOG_DIR": str(tmp_path / "logs"),
                              "PKB_EMBEDDING_BACKEND": "hashing", "PKB_VECTOR_BACKEND": "memory", "PKB_RERANKER_BACKEND": "none",
                              "PKB_STATIC_DIR": str(tmp_path / "no-static")}, use_dotenv=False, toml_path=tmp_path / "absent.toml")


@pytest.fixture
def make_services(settings):
    """Factory for a fully wired in-process system. Workers are not started: tests call `process` explicitly or `wait_idle`."""
    created = []

    def _make(*llm_responses, reranker="lexical", start_worker=False):
        rr = LexicalReranker() if reranker == "lexical" else reranker
        svc = build_services(settings, llm=FakeLLM(*llm_responses), embedder=HashingEmbedder(), store=InMemoryVectorStore(), reranker=rr,
                             db=Database(":memory:"), start_worker=start_worker)
        created.append(svc)
        return svc

    yield _make
    for s in created:
        s.manager.shutdown(wait=False)
        s.db.close()


def ingest_text(svc, name: str, text: str, **kw):
    """Upload a document and process it synchronously (no worker thread)."""
    doc, ver = svc.ingestion.register_upload(name, text.encode("utf-8"), **kw)
    assert svc.ingestion.process(doc["id"], ver["version"]), svc.db.get_document(doc["id"])["last_error"]
    return svc.db.get_document(doc["id"])


LEARNING = """# Optimization notes

## Learning rate
The learning rate controls the size of each gradient descent step. A learning rate of 0.01 is the default in these notes.
If the learning rate is too large the loss diverges; if it is too small training is slow.

## Momentum
Momentum accumulates a moving average of past gradients. A momentum coefficient of 0.9 is typical.
"""

DATABASES = """# Databases

## Transactions
A transaction is atomic: either all of its operations take effect or none do. The ACID properties are atomicity, consistency,
isolation and durability.

## Indexes
An index speeds up reads at the cost of slower writes. A B-tree index keeps keys sorted.
"""

COOKING = """# Pasta notes

Boil the pasta in salted water for ten minutes. Toss with olive oil and garlic. Serve with parmesan cheese.
"""
