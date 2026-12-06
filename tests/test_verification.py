"""Citation verifier, conflict grounding and evidence assessment: pure functions over synthetic passages."""

import json

import pytest

from pkb import assessment, verification
from pkb.assessment import Thresholds
from pkb.models import Passage


def P(i, text, doc="d1", name="notes.md", page=None, heading="", rerank=None, dense=None):
    scores = {}
    if rerank is not None:
        scores["rerank"] = rerank
    if dense is not None:
        scores["dense"] = dense
    return Passage(chunk_id=f"{doc}:v1:{i:04d}", document_id=doc, document_name=name, version=1, idx=i, page=page, heading=heading, text=text, scores=scores)


PASSAGES = [
    P(0, "The learning rate controls the size of each gradient descent step. A learning rate of 0.01 is the default in these notes.", heading="Learning rate"),
    P(1, "Momentum accumulates a moving average of past gradients. A momentum coefficient of 0.9 is typical.", heading="Momentum", page=3),
]


def V(answer, **kw):
    return verification.verify_answer(answer, PASSAGES, **kw)


# ---- markers ---------------------------------------------------------------------------------------------------------
def test_marker_parsing_and_stripping():
    assert verification.extract_markers("a [S1] b [S2][S3] c [S4, S5] d [s6]") == [1, 2, 3, 4, 5]
    assert verification.strip_markers("The rate is 0.01 [S1] .") == "The rate is 0.01."


def test_citation_after_the_full_stop_belongs_to_the_previous_sentence():
    for text in ("The default learning rate is 0.01 [S1].", "The default learning rate is 0.01. [S1]", "The default learning rate is 0.01.[S1]"):
        v = V(text)
        assert v.text == "The default learning rate is 0.01. [1]" and v.stats["supported"] == 1 and v.stats["uncited"] == 0, text
    two = V("The default learning rate is 0.01. [S1] A momentum coefficient of 0.9 is typical. [S2][S2]")
    assert two.stats["supported"] == 2 and [c.n for c in two.citations] == [1, 2]


# ---- support ---------------------------------------------------------------------------------------------------------
def test_supported_sentence_is_kept_and_cited_from_stored_metadata():
    v = V("The default learning rate is 0.01 [S1].")
    assert v.text == "The default learning rate is 0.01. [1]" and v.stats["supported"] == 1 and not v.removed
    c = v.citations[0]
    assert (c.n, c.document_name, c.heading, c.page) == (1, "notes.md", "Learning rate", None)
    assert c.excerpt == PASSAGES[0].text and "0.01" in c.highlight and c.sentences == [0]


def test_number_mismatch_makes_a_sentence_unsupported():
    v = V("The default learning rate is 0.05 [S1].")
    assert v.stats["unsupported"] == 1 and v.text == "" and v.removed[0]["reason"] == "unsupported"


def test_invented_marker_is_counted_and_never_becomes_a_citation():
    v = V("The default learning rate is 0.01 [S9].")
    assert v.stats["invalid_markers"] == 1 and v.stats["uncited"] == 1 and v.citations == [] and v.text == ""


def test_uncited_claim_is_removed_when_enforcing_and_kept_otherwise():
    text = "The default learning rate is 0.01 [S1]. Gradient descent always converges to the global minimum on every problem."
    strict, lenient = V(text), V(text, enforce=False)
    assert strict.text == "The default learning rate is 0.01. [1]" and strict.stats["uncited"] == 1
    assert "global minimum" in lenient.text and lenient.stats["uncited"] == 1 and lenient.stats["enforced"] is False


def test_partial_answer_keeps_only_grounded_sentences():
    v = V("Momentum coefficient 0.9 is typical [S2]. Adam always outperforms momentum on language tasks [S2].")
    assert v.text == "Momentum coefficient 0.9 is typical. [1]" and v.stats["removed"] == 1
    assert v.citations[0].page == 3


def test_citations_are_renumbered_by_first_use():
    v = V("A momentum coefficient of 0.9 is typical [S2]. The learning rate default is 0.01 [S1].")
    assert v.text == "A momentum coefficient of 0.9 is typical. [1] The learning rate default is 0.01. [2]"
    assert v.citations[0].chunk_id.endswith("0001")  # S2 was cited first, so it is displayed as [1]


def test_multi_citation_sentence_shows_only_contributing_passages():
    v = V("The learning rate default is 0.01 and momentum coefficient 0.9 is typical [S1][S2].")
    assert v.stats["supported"] == 1 and len(v.citations) == 2 and v.text.endswith("typical. [1][2]")


def test_short_and_hedge_sentences_are_not_treated_as_claims():
    v = V("Yes. The passages do not mention weight decay. The default learning rate is 0.01 [S1].")
    assert v.stats["claims"] == 1 and "weight decay" in v.text and v.stats["removed"] == 0


def test_a_hedge_word_does_not_exempt_a_cited_claim_from_checking():
    v = V("The newer document says the learning rate default is 0.99 [S1].")  # 'newer' is a hedge word, but the sentence cites
    assert v.stats["unsupported"] == 1 and v.text == ""


def test_support_threshold_is_configurable():
    s = "The default learning rate is 0.01 and it was introduced by Adam in 2014 [S1]."
    assert V(s, support_min=0.9).stats["unsupported"] == 1
    assert V(s, support_min=0.3).stats["supported"] == 0 or V(s, support_min=0.3).stats["unsupported"] == 1  # '2014' is absent: numbers must match


def test_best_matching_sentence_is_highlighted():
    v = V("A momentum coefficient of 0.9 is typical [S2].")
    assert v.citations[0].highlight.startswith("A momentum coefficient")


# ---- conflict ---------------------------------------------------------------------------------------------------------
def test_conflict_needs_two_documents():
    a = verification.verify_answer("The limit is 100 requests [S1], but the other document says 200 requests [S2].",
                                   [P(0, "The API limit is 100 requests per minute.", doc="a"), P(0, "The API limit is 200 requests per minute.", doc="b")])
    assert verification.conflict_is_grounded(a.citations)
    one = verification.verify_answer("The limit is 100 requests [S1].", [P(0, "The API limit is 100 requests per minute.", doc="a")])
    assert not verification.conflict_is_grounded(one.citations)


def test_conflict_note_keeps_only_supported_sentences():
    ps = [P(0, "The API limit is 100 requests per minute.", doc="a"), P(0, "The API limit is 200 requests per minute.", doc="b")]
    note = "The two sources give different limits. The API limit is 500 requests per minute according to the vendor."
    kept = verification.verify_note(note, ps)
    assert "different limits" in kept and "500" not in kept
    assert verification.verify_note(None, ps) is None


# ---- assessment ---------------------------------------------------------------------------------------------------------
def test_relevance_uses_rerank_then_dense_then_rrf():
    assert assessment.passage_relevance(P(0, "x", rerank=0.8, dense=0.3)) == 0.8
    assert assessment.passage_relevance(P(0, "x", dense=0.4)) == 0.4
    p = P(0, "x")
    p.scores["rrf"] = 2 / 61
    assert assessment.passage_relevance(p) == pytest.approx(1.0)


def test_term_coverage():
    assert assessment.term_coverage("learning rate default", PASSAGES) == pytest.approx(1.0)
    assert assessment.term_coverage("capital of mongolia", PASSAGES) == 0.0
    assert assessment.term_coverage("learning rate of mongolia", PASSAGES) == pytest.approx(2 / 3)


def test_verdicts_follow_the_thresholds():
    th = Thresholds(t_low=0.2, t_high=0.6, c_low=0.3, c_high=0.6, calibrated=True)
    good = [P(0, PASSAGES[0].text, rerank=0.9), P(1, PASSAGES[1].text, rerank=0.4)]
    assert assessment.assess("what is the default learning rate", good, th).verdict == "sufficient"
    mid = [P(0, PASSAGES[0].text, rerank=0.4)]
    a = assessment.assess("what is the default learning rate", mid, th)
    assert a.verdict == "weak" and a.calibrated
    low = [P(0, PASSAGES[0].text, rerank=0.05)]
    b = assessment.assess("what is the default learning rate", low, th)
    assert b.verdict == "insufficient" and "below" in b.reasons[0]
    off = assessment.assess("capital of mongolia", good, th)
    assert off.verdict == "insufficient" and "terms" in off.reasons[0]
    assert assessment.assess("anything", [], th).verdict == "insufficient"


def test_thresholds_roundtrip_and_model_mismatch(tmp_path):
    path = tmp_path / "calibration.json"
    Thresholds(0.15, 0.55, 0.3, 0.6, True, {"reranker": "r1", "embedder": "e1"}).save(path)
    t = Thresholds.load(path, reranker="r1", embedder="e1")
    assert t.calibrated and (t.t_low, t.t_high) == (0.15, 0.55)
    assert not Thresholds.load(path, reranker="other", embedder="e1").calibrated  # calibrated for different models: ignored
    assert not Thresholds.load(tmp_path / "missing.json").calibrated
    path.write_text("{broken", encoding="utf-8")
    assert not Thresholds.load(path).calibrated
    path.write_text(json.dumps({"t_low": 0.1}), encoding="utf-8")
    assert not Thresholds.load(path).calibrated


# ---- sentences the model forgot to cite -------------------------------------------------------------------------------------
def test_uncited_sentence_is_attached_to_the_passage_that_contains_it():
    ps = [P(0, "Termination: either party may terminate with 60 days written notice.", name="contract.pdf"), P(1, "Monthly fee: 4,800 USD.", name="contract.pdf")]
    v = verification.verify_answer("60 days", ps)
    assert v.text == "60 days [1]" and v.stats["auto_cited"] == 1 and v.stats["uncited"] == 0 and v.removed == []
    assert [c.chunk_id for c in v.citations] == [ps[0].chunk_id]


def test_uncited_sentence_that_no_passage_supports_is_still_removed():
    ps = [P(0, "Termination: either party may terminate with 60 days written notice.")]
    v = verification.verify_answer("The notice period is 90 days.", ps)
    assert v.text == "" and v.stats["uncited"] == 1 and v.stats["auto_cited"] == 0


def test_auto_citation_is_off_when_not_enforcing():
    ps = [P(0, "Termination: either party may terminate with 60 days written notice.")]
    v = verification.verify_answer("60 days", ps, enforce=False)
    assert v.stats["auto_cited"] == 0 and v.citations == []
