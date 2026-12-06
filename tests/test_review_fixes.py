"""Regression tests for defects found by the independent review (each test failed or could not have passed before its fix)."""

import math

import pytest
import requests

from conftest import DATABASES, LEARNING, ingest_text
from pkb import verification
from pkb.errors import Busy, LLMError
from pkb.ingestion.pipeline import safe_filename
from pkb.llm import OllamaClient
from pkb.models import Passage
from pkb.rerank import CrossEncoderReranker


# ---- reranker: logits requested explicitly, sigmoid applied exactly once ----------------------------------------------------------------
class FakeCrossEncoder:
    def __init__(self, logits, kw_name="activation_fn"):
        self.logits, self.kw_name, self.seen = logits, kw_name, None

    def predict(self, pairs, batch_size=16, show_progress_bar=False, **kw):
        if set(kw) - {self.kw_name}:
            raise TypeError("unexpected keyword")  # emulates the other library version
        self.seen = kw
        return self.logits


@pytest.mark.parametrize("kw_name", ["activation_fn", "activation_fct"])
def test_reranker_requests_raw_logits_and_squashes_once(kw_name):
    rr = CrossEncoderReranker("fake")
    rr._model = FakeCrossEncoder([-4.0, 0.0, 4.0], kw_name)
    scores = rr.score("q", ["a", "b", "c"])
    assert scores == pytest.approx([1 / (1 + math.exp(4)), 0.5, 1 / (1 + math.exp(-4))])
    assert kw_name in rr._model.seen and rr._model.seen[kw_name](7) == 7  # identity activation was passed
    assert scores[0] < 0.1 < 0.9 < scores[2]  # a double sigmoid would keep everything inside [0.5, 0.73]


# ---- file names ---------------------------------------------------------------------------------------------------------------------------
def test_long_file_names_keep_their_extension():
    name = "A very long academic paper title " * 6 + ".pdf"
    out = safe_filename(name)
    assert len(out) <= 100 and out.endswith(".pdf")
    assert safe_filename("x" * 150) == "x" * 100  # no extension: plain truncation


def test_a_long_named_file_is_ingested(make_services):
    svc = make_services()
    doc = ingest_text(svc, "Notes on optimisation and the many things I learned this semester " * 3 + ".txt", LEARNING)
    assert doc["status"] == "indexed" and doc["chunk_count"] > 0


# ---- repair must not race the worker -------------------------------------------------------------------------------------------------
def test_repair_is_refused_while_documents_are_processing(make_services):
    svc = make_services()
    svc.ingestion.register_upload("queued.md", LEARNING.encode())  # registered, not yet processed
    with pytest.raises(Busy):
        svc.ingestion.check_index(repair=True)
    assert "ok" in svc.ingestion.check_index()  # a read-only check is always allowed


# ---- reindex and retry pick the right version ----------------------------------------------------------------------------------------
def test_reindex_uses_the_active_version_not_a_failed_update(make_services, monkeypatch):
    svc = make_services()
    doc = ingest_text(svc, "notes.md", LEARNING)
    _, bad = svc.ingestion.register_update(doc["id"], "notes.md", (LEARNING + "\nA different tail about momentum.\n").encode())
    monkeypatch.setattr(svc.embedder, "embed_documents", lambda texts: (_ for _ in ()).throw(RuntimeError("boom")))
    assert svc.ingestion.process(doc["id"], bad["version"]) is False
    monkeypatch.undo()
    _, new = svc.ingestion.register_reindex(doc["id"])
    assert svc.db.get_version(doc["id"], new["version"])["sha256"] == svc.db.get_version(doc["id"], 1)["sha256"]


def test_retry_ignores_failed_versions_older_than_the_active_one(make_services):
    svc = make_services()
    doc = ingest_text(svc, "notes.md", LEARNING)
    old = svc.db.create_version(document_id=doc["id"], filename="x.md", sha256="deadbeef", size_bytes=1, stored_path=None)
    svc.db.update_version(doc["id"], old["version"], status="failed", error="old failure")
    svc.db.update_version(doc["id"], 1, status="superseded")  # emulate: a later version (3) becomes active
    newer = svc.db.create_version(document_id=doc["id"], filename="n.md", sha256="cafe", size_bytes=1, stored_path=None)
    svc.db.update_version(doc["id"], newer["version"], status="indexed")
    svc.db.update_document(doc["id"], active_version=newer["version"], status="indexed")
    from pkb.errors import BadRequest

    with pytest.raises(BadRequest):
        svc.ingestion.register_retry(doc["id"])


# ---- verification: short numeric claims and hedged-but-factual sentences ---------------------------------------------------------------
def P(i, text, doc="d1"):
    return Passage(chunk_id=f"{doc}:v1:{i:04d}", document_id=doc, document_name="n.md", version=1, idx=i, page=None, heading="", text=text, scores={})


PASS = [P(0, "Revenue grew by 12 percent during the year across every region of the company.")]


def test_short_sentence_with_a_wrong_number_is_removed():
    v = verification.verify_answer("Revenue fell 40% [S1].", PASS)
    assert v.text == "" and v.stats["unsupported"] == 1


def test_short_sentence_with_a_correct_number_is_kept():
    v = verification.verify_answer("Revenue grew 12% [S1].", PASS)
    assert "12%" in v.text and v.stats["supported"] == 1


def test_uncited_hedge_word_does_not_exempt_a_factual_sentence_with_a_number():
    v = verification.verify_answer("Older versions shipped with a five-year warranty and 24 free updates.", PASS)
    assert v.text == "" and v.stats["uncited"] == 1


def test_genuine_short_hedges_are_still_exempt():
    v = verification.verify_answer("Revenue grew by 12 percent [S1]. The documents do not say anything about profit.", PASS)
    assert "do not say" in v.text and v.stats["removed"] == 0


def test_cited_meta_sentence_is_not_removed():
    two = [P(0, "The handbook says sessions last 25 minutes with a short break.", "d1"), P(1, "The minutes say sessions last 50 minutes before a break.", "d2")]
    v = verification.verify_answer("The sources disagree. [S1][S2]", two)
    assert v.stats["removed"] == 0


# ---- LLM: a timeout is not reported as "cannot reach" -----------------------------------------------------------------------------------
class TimeoutSession:
    def post(self, *a, **k):
        raise requests.Timeout("slow")

    get = post


def test_ollama_timeout_has_its_own_message():
    c = OllamaClient("http://x", "m", {}, timeout=5, session=TimeoutSession())
    with pytest.raises(LLMError) as ei:
        c.chat_json([{"role": "user", "content": "hi"}], {"type": "object"})
    assert ei.value.code == "llm" and "PKB_REQUEST_TIMEOUT_S" in ei.value.hint and "Cannot reach" not in str(ei.value)


# ---- API: whitespace-only names are rejected ------------------------------------------------------------------------------------------------
def test_patch_with_blank_name_is_a_400(make_services):
    from fastapi.testclient import TestClient

    from pkb.api.app import create_app

    svc = make_services()
    doc = ingest_text(svc, "a.md", DATABASES)
    r = TestClient(create_app(svc), raise_server_exceptions=False).patch(f"/api/documents/{doc['id']}", json={"name": "   "})
    assert r.status_code == 400 and r.json()["error"]["code"] == "bad_request"
    assert svc.db.get_document(doc["id"])["name"] == "a.md"
