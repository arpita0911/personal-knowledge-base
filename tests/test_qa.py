"""Question answering across the four arms with a scripted LLM over small synthetic documents."""

import pytest

from conftest import COOKING, DATABASES, LEARNING, answer, ingest_text
from pkb.assessment import Thresholds
from pkb.errors import LLMUnavailable
from pkb.qa import EMPTY_LIBRARY_MESSAGE, INSUFFICIENT_MESSAGE, UNGROUNDED_MESSAGE


def S(svc, question, contains):
    """Passage number [S#] that the model will see for the first retrieved passage containing `contains` (A3 pipeline)."""
    ret = svc.retriever.retrieve(question, mode="hybrid", rerank=True)
    for i, p in enumerate(ret.passages, start=1):
        if contains in p.text:
            return f"[S{i}]"
    raise AssertionError(f"no retrieved passage contains {contains!r}")


@pytest.fixture
def library(make_services):
    def _build(*responses, **kw):
        svc = make_services(*responses, **kw)
        docs = {"learning": ingest_text(svc, "optimization.md", LEARNING), "db": ingest_text(svc, "databases.md", DATABASES),
                "cook": ingest_text(svc, "pasta.txt", COOKING)}
        return svc, docs
    return _build


Q = "What is the default learning rate?"


def test_a3_grounded_answer_has_metadata_citations(library):
    svc, docs = library()
    m = S(svc, Q, "0.01")
    svc.llm.queue.append(answer(f"The default learning rate is 0.01 {m}."))
    r = svc.qa.answer(Q, "A3")
    assert r["status"] == "answered" and r["answer"] == "The default learning rate is 0.01. [1]"
    c = r["citations"][0]
    assert c["document_name"] == "optimization.md" and c["heading"] == "Learning rate" and "0.01" in c["excerpt"] and "0.01" in c["highlight"]
    assert r["assessment"]["verdict"] in ("sufficient", "weak") and r["verification"]["supported"] == 1
    assert any(p["cited"] for p in r["retrieved"]) and set(r["timings_ms"]) >= {"retrieve", "assess", "generate", "verify", "total"}
    assert r["id"] and svc.db.get_query(r["id"])["response"]["answer"] == r["answer"]  # history keeps the full response


def test_a3_removes_sentences_the_passages_do_not_support(library):
    svc, _ = library()
    m = S(svc, Q, "0.01")
    svc.llm.queue.append(answer(f"The default learning rate is 0.01 {m}. The learning rate was chosen by a committee in 1997 {m}."))
    r = svc.qa.answer(Q, "A3")
    assert r["answer"] == "The default learning rate is 0.01. [1]" and r["verification"]["unsupported"] == 1
    assert any("removed" in w for w in r["warnings"])


def test_a3_refuses_when_nothing_survives_verification(library):
    svc, _ = library()
    m = S(svc, Q, "0.01")
    svc.llm.queue.append(answer(f"The default learning rate is 0.5 {m}."))
    r = svc.qa.answer(Q, "A3")
    assert r["status"] == "insufficient" and r["answer"] == UNGROUNDED_MESSAGE and r["citations"] == []


def test_invented_citation_marker_is_never_displayed(library):
    svc, _ = library()
    svc.llm.queue.append(answer("The default learning rate is 0.01 [S9]."))
    r = svc.qa.answer(Q, "A3")
    assert r["status"] == "insufficient" and r["citations"] == [] and r["verification"]["invalid_markers"] == 1


def test_a2_does_not_verify_but_counts_the_problem(library):
    svc, _ = library()
    svc.llm.queue.append(answer("The default learning rate is 0.01 [S9]. It was chosen in 1997 [S1]."))
    r = svc.qa.answer(Q, "A2")
    assert r["status"] == "answered" and "chosen in 1997" in r["answer"] and r["verification"]["invalid_markers"] == 1 and r["assessment"] is None
    assert r["verification"]["enforced"] is False


def test_unanswerable_question_is_refused_before_generation_in_a3(library):
    svc, _ = library()
    r = svc.qa.answer("What is the capital of Mongolia?", "A3")
    assert r["status"] == "insufficient" and r["answer"] == INSUFFICIENT_MESSAGE and svc.llm.calls == []
    assert r["assessment"]["verdict"] == "insufficient" and r["assessment"]["reasons"] and r["retrieved"] is not None


def test_a2_answers_the_same_unanswerable_question_from_whatever_it_retrieved(library):
    svc, _ = library(answer("The capital of Mongolia is Ulaanbaatar.", "answered"))
    r = svc.qa.answer("What is the capital of Mongolia?", "A2")
    assert r["status"] == "answered" and "Ulaanbaatar" in r["answer"] and len(svc.llm.calls) == 1  # no evidence check: the failure A3 prevents


def test_model_can_report_insufficient_evidence(library):
    svc, _ = library(answer("The passages do not say.", "insufficient"))
    r = svc.qa.answer(Q, "A3")
    assert r["status"] == "insufficient" and r["answer"] == INSUFFICIENT_MESSAGE and r["citations"] == []


def test_empty_library(make_services):
    svc = make_services()
    r = svc.qa.answer("anything at all", "A3")
    assert r["status"] == "insufficient" and r["answer"] == EMPTY_LIBRARY_MESSAGE and svc.llm.calls == []


def test_conflicting_documents_are_exposed(make_services):
    svc = make_services()
    ingest_text(svc, "api-v1.md", "# Limits\n\nThe API rate limit is 100 requests per minute for every client.\n", doc_date="2024-01-01")
    ingest_text(svc, "api-v2.md", "# Limits\n\nThe API rate limit is 200 requests per minute for every client.\n", doc_date="2025-06-01")
    q = "What is the API rate limit per minute?"
    ret = svc.retriever.retrieve(q, mode="hybrid", rerank=True)
    n100 = next(i for i, p in enumerate(ret.passages, 1) if "100 requests" in p.text)
    n200 = next(i for i, p in enumerate(ret.passages, 1) if "200 requests" in p.text)
    svc.llm.queue.append(answer(f"One document gives a limit of 100 requests per minute [S{n100}], another gives 200 requests per minute [S{n200}].", "conflict",
                                "The documents disagree: one says 100 requests per minute and the other says 200 requests per minute."))
    r = svc.qa.answer(q, "A3")
    assert r["status"] == "conflict" and len(r["citations"]) == 2 and {c["document_name"] for c in r["citations"]} == {"api-v1.md", "api-v2.md"}
    assert "disagree" in r["conflict_note"]
    assert {p["doc_date"] for p in r["retrieved"]} == {"2024-01-01", "2025-06-01"}
    assert "dated 2025-06-01" in svc.llm.calls[0]["messages"][1]["content"]  # the model is told which source is newer


def test_conflict_claim_with_a_single_source_is_downgraded(library):
    svc, _ = library()
    m = S(svc, Q, "0.01")
    svc.llm.queue.append(answer(f"The default learning rate is 0.01 {m}.", "conflict", "The sources disagree."))
    r = svc.qa.answer(Q, "A3")
    assert r["status"] == "answered" and r["conflict_note"] is None and any("conflict" in w for w in r["warnings"])


def test_weak_evidence_adds_a_qualification_instruction(library):
    svc, _ = library()
    svc.qa._thresholds = lambda: Thresholds(t_low=0.0, t_high=0.99, c_low=0.0, c_high=0.99, calibrated=True)
    m = S(svc, Q, "0.01")
    svc.llm.queue.append(answer(f"The default learning rate is 0.01 {m}."))
    r = svc.qa.answer(Q, "A3")
    assert r["assessment"]["verdict"] == "weak" and "may be incomplete" in svc.llm.calls[0]["messages"][0]["content"]
    assert not any("calibrated yet" in w for w in r["warnings"])


def test_uncalibrated_thresholds_are_disclosed_in_the_assessment_not_as_a_warning(library):
    svc, _ = library()
    m = S(svc, Q, "0.01")
    svc.llm.queue.append(answer(f"The default learning rate is 0.01 {m}."))
    r = svc.qa.answer(Q, "A3")
    assert r["assessment"]["calibrated"] is False  # shown in the "how this answer was built" panel
    assert not any("calibrate" in w for w in r["warnings"])  # calibrating on the synthetic benchmark corpus would not suit a personal library


def test_llm_outage_still_returns_the_retrieved_evidence(library):
    svc, _ = library(LLMUnavailable("Cannot reach Ollama"))
    r = svc.qa.answer(Q, "A3")
    assert r["status"] == "error" and r["error"]["code"] == "llm_unavailable" and "Start Ollama" in r["error"]["hint"]
    assert r["retrieved"] and r["answer"] == ""


def test_scoping_to_documents_and_collections(library):
    svc, docs = library(answer("Not covered by this document.", "insufficient"))
    col = svc.db.create_collection("cooking")
    svc.db.update_document(docs["cook"]["id"], collection_id=col["id"])
    r = svc.qa.answer("How long do I boil the pasta?", "A2", document_ids=[docs["learning"]["id"]], record=False)
    assert all(p["document_id"] == docs["learning"]["id"] for p in r["retrieved"]) and "id" not in r
    svc.llm.queue.append(answer("Ten minutes [S1]."))
    r2 = svc.qa.answer("How long do I boil the pasta?", "A2", collection_ids=[col["id"]])
    assert {p["document_id"] for p in r2["retrieved"]} == {docs["cook"]["id"]}


def test_arms_differ_only_in_the_components_under_test(library):
    svc, _ = library(*[answer("The default is 0.01 [S1].")] * 4)
    svc.qa._thresholds = lambda: Thresholds(t_low=0.0, t_high=0.0, c_low=0.0, c_high=0.0, calibrated=True)  # never "weak": same prompt for all arms
    runs = {arm: svc.qa.answer(Q, arm, record=False) for arm in ("A0", "A1", "A2", "A3")}
    a0 = runs["A0"]["retrieval"]
    assert a0["mode"] == "dense" and not a0["reranked"] and a0["dropped_obsolete"] == 0 and a0["named_documents"] == []
    assert "retrieve_sparse" not in runs["A0"]["timings_ms"] and "retrieve_sparse" in runs["A1"]["timings_ms"]
    assert not runs["A1"]["retrieval"]["reranked"] and runs["A2"]["retrieval"]["reranked"] and runs["A3"]["retrieval"]["reranked"]
    assert runs["A2"]["assessment"] is None and runs["A3"]["assessment"] is not None
    prompts = {c["messages"][0]["content"] for c in svc.llm.calls}
    assert len(prompts) == 1  # the generator prompt is identical across arms (no weak-evidence note here)


def test_missing_reranker_is_reported_not_hidden(make_services):
    svc = make_services(reranker=None)
    ingest_text(svc, "optimization.md", LEARNING)
    svc.llm.queue.append(answer("The default is 0.01 [S1]."))
    r = svc.qa.answer(Q, "A2")
    assert not r["retrieval"]["reranked"] and any("reranker is disabled" in w for w in r["warnings"])


def test_page_numbers_flow_into_citations(make_services):
    pytest.importorskip("pypdf")
    from pkb.evaluation.pdfwriter import build_pdf

    svc = make_services()
    pdf = build_pdf(["Cover page with an unrelated title.", "The retry limit for failed jobs is five attempts before the job is dead-lettered.",
                     "Appendix about colours and fonts used in the user interface."], title="Runbook")
    doc, ver = svc.ingestion.register_upload("runbook.pdf", pdf)
    assert svc.ingestion.process(doc["id"], ver["version"])
    q = "What is the retry limit for failed jobs?"
    n = S(svc, q, "retry limit")
    svc.llm.queue.append(answer(f"The retry limit is five attempts {n}."))
    r = svc.qa.answer(q, "A3")
    assert r["status"] == "answered" and r["citations"][0]["page"] == 2 and r["citations"][0]["document_name"] == "runbook.pdf"
