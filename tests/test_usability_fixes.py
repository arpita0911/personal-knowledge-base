"""Regression tests for defects found while using the app on real grade cards and resumes (marksheets, resumes, short PDFs)."""

import pytest

from pkb import assessment, verification
from pkb.assessment import Thresholds
from pkb.config import load_settings
from pkb.ingestion.chunking import ChunkParams, chunk_section, sentence_spans
from pkb.ingestion.pipeline import display_name, embedding_text
from pkb.models import ChunkDraft, Passage, Section
from pkb.textutil import expand_abbreviations, sentence_support


def P(i, text, rerank=None, dense=None, name="1st year.pdf", page=1):
    scores = {k: v for k, v in (("rerank", rerank), ("dense", dense)) if v is not None}
    return Passage(chunk_id=f"d:v1:{i:04d}", document_id="d", document_name=name, version=1, idx=i, page=page, heading="", text=text, scores=scores)


GRADE_CARD = ("UNIVERSITY OF PETROLEUM & ENERGY STUDIES GRADE CARD Name:A Singh Program:B.TECH(HONS.) COMPUTER SCIENCE & ENGG. SEMESTER:1 "
              "Course Code Course Name Credits Grade CSEG1025 Programming in C 3 A+ SSEN0101 Environ. Sustainability & Climate Change 2 A+ "
              "TotalCredits: 22 Semester Result : SGPA Qualifying Criteria Met SGPA 9.00/10 CGPA 8.82")


# ---- evidence gate ------------------------------------------------------------------------------------------------------
def test_uncalibrated_low_reranker_score_does_not_refuse():
    """A cross-encoder trained on web search scores grade-card text near zero; with the default thresholds that must not refuse."""
    ps = [P(0, GRADE_CARD, rerank=0.0001)]
    a = assessment.assess("how much did i score in sem 1", ps, Thresholds())
    assert a.verdict == "weak" and a.relevance < 0.1


def test_calibrated_low_relevance_still_refuses():
    ps = [P(0, GRADE_CARD, rerank=0.0001)]
    th = Thresholds(t_low=0.2, t_high=0.6, c_low=0.25, c_high=0.5, calibrated=True)
    assert assessment.assess("how much did i score in sem 1", ps, th).verdict == "insufficient"


def test_uncovered_question_is_refused_even_uncalibrated():
    ps = [P(0, GRADE_CARD, rerank=0.9)]
    assert assessment.assess("what is the capital of mongolia", ps, Thresholds()).verdict == "insufficient"


def test_task_words_do_not_count_against_coverage():
    ps = [P(0, "Education B.Tech in Computer Science and Engineering resume skills Python")]
    assert assessment.term_coverage("summarise my newest document", ps) == 1.0  # nothing left to look for: not penalised
    assert assessment.term_coverage("compare my python skills", ps) == 1.0


def test_relevance_is_the_best_passage_not_the_first():
    ps = [P(0, "x", rerank=0.1), P(1, "y", rerank=0.9)]
    assert assessment.features("q", ps)["relevance"] == 0.9


def test_sem_is_expanded_to_semester():
    assert expand_abbreviations("how much did i score in sem 1") == "how much did i score in semester 1"
    assert expand_abbreviations("Sem 2 and semester 3, seminar") == "semester 2 and semester 3, seminar"
    assert assessment.term_coverage("sgpa in sem 1", [P(0, GRADE_CARD)]) == 1.0


# ---- citation verifier: numbers match by value --------------------------------------------------------------------------
@pytest.mark.parametrize("claim", ["Your SGPA in semester 1 was 9.00", "Your SGPA in semester 1 was 9.0", "Your SGPA in semester 1 was 9"])
def test_number_formatting_does_not_unsupport_a_sentence(claim):
    assert sentence_support(claim, "Semester 1 TotalCredits: 22 SGPA 9.00/10 CGPA 8.82") == 1.0


def test_different_number_is_still_unsupported():
    assert sentence_support("Your SGPA in semester 1 was 9.5", "Semester 1 SGPA 9.00/10") == 0.0
    v = verification.verify_answer("Your SGPA in semester 1 was 9.0 [S1].", [P(0, "Semester 1 TotalCredits: 22 SGPA 9.00/10")])
    assert v.stats["unsupported"] == 0 and v.removed == []


# ---- chunking -----------------------------------------------------------------------------------------------------------
def test_abbreviations_do_not_end_sentences():
    text = "Program: B.Tech (Hons.) CSE Academic Session 2023 Environ. Sustainability and Climate Change 2 A+ Dr. Rao signed it."
    spans = sentence_spans(text)
    assert [text[a:b] for a, b in spans] == [text]


def test_real_sentences_still_split():
    text = "The rate is 0.01. It was chosen later. Is that fine? Yes."
    assert len(sentence_spans(text)) == 4


def test_a_short_page_stays_one_chunk_so_header_and_figures_stay_together():
    params = ChunkParams()
    section = Section(text=GRADE_CARD, page=1)
    assert len(GRADE_CARD) < params.chunk_chars * params.whole_section_factor
    chunks = chunk_section(section, params, 0)
    assert len(chunks) == 1 and "SEMESTER:1" in chunks[0].text and "SGPA 9.00" in chunks[0].text


def test_a_long_page_is_still_split():
    long = " ".join(f"Sentence number {i} says something useful about topic {i}." for i in range(80))
    assert len(chunk_section(Section(text=long, page=1), ChunkParams(), 0)) > 1


def test_embedding_text_carries_document_name_and_page():
    d = ChunkDraft(idx=0, text="SGPA 9.00", page_start=2, page_end=2, heading="", section_idx=0, char_start=0, char_end=9)
    assert embedding_text("1st year.pdf", d) == "1st year, page 2\nSGPA 9.00"


# ---- names, config ------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("raw,shown", [("Resume (1).pdf", "Resume (1).pdf"), ("résumé final.pdf", "résumé final.pdf"), ("मार्कशीट.pdf", "मार्कशीट.pdf"),
                                       ("C:\\fakepath\\a b.pdf", "a b.pdf"), ("../../etc/x.txt", "x.txt"), ("", "file")])
def test_display_name_keeps_the_real_file_name(raw, shown):
    assert display_name(raw) == shown


def test_query_prefix_keeps_a_separating_space(tmp_path):
    s = load_settings(env={"PKB_EMBEDDING_QUERY_PREFIX": "Represent this sentence for searching relevant passages:"}, use_dotenv=False,
                      toml_path=tmp_path / "none.toml")
    assert s.embedding_query_prefix.endswith(": ")
    s2 = load_settings(env={}, use_dotenv=False, toml_path=tmp_path / "none.toml")
    assert s2.embedding_query_prefix.endswith(": ") and not s2.embedding_query_prefix.endswith("  ")
    s3 = load_settings(env={"PKB_EMBEDDING_QUERY_PREFIX": ""}, use_dotenv=False, toml_path=tmp_path / "none.toml")
    assert s3.embedding_query_prefix.endswith(": ")  # empty means "use the default"
