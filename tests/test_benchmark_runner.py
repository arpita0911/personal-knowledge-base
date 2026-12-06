"""The shipped benchmark and corpus, and the whole evaluation harness end to end with an oracle LLM (no model, no network).

The corpus is rendered to real TXT/MD/DOCX/PDF files and extracted with the application's own extractors, so these tests prove
that every gold quote is present verbatim (and on the right PDF page) in what the system will actually index."""

import json
import re
from pathlib import Path

import pytest

pytest.importorskip("pypdf")
pytest.importorskip("docx")

from conftest import FakeLLM  # noqa: E402
from pkb.config import PROJECT_ROOT, load_settings  # noqa: E402
from pkb.db import Database  # noqa: E402
from pkb.embeddings import HashingEmbedder  # noqa: E402
from pkb.errors import ConfigError  # noqa: E402
from pkb.evaluation import corpus, metrics, runner, runs  # noqa: E402
from pkb.evaluation.benchmark import Benchmark, Question, category_counts, file_sha256, load_benchmark, validate_benchmark  # noqa: E402
from pkb.llm import LLMResult  # noqa: E402
from pkb.rerank import LexicalReranker  # noqa: E402
from pkb.services import build_services  # noqa: E402
from pkb.vectorstore import InMemoryVectorStore  # noqa: E402

BM_PATH = PROJECT_ROOT / "eval" / "benchmark.yaml"
SRC = PROJECT_ROOT / "eval" / "corpus_src"


@pytest.fixture(scope="module")
def bm():
    return load_benchmark(BM_PATH)


@pytest.fixture(scope="module")
def entries(tmp_path_factory):
    return corpus.build_corpus(SRC, tmp_path_factory.mktemp("corpus"))


# ---- benchmark shape --------------------------------------------------------------------------------------------------------------
def test_benchmark_has_the_planned_size_and_mix(bm):
    assert len(bm.questions) == 72
    assert category_counts(bm) == {"single_fact": 14, "terminology": 10, "multi_section": 8, "cross_document": 10, "comparison": 8, "unanswerable": 12, "conflict": 10}
    dev = [q for q in bm.questions if q.split == "dev"]
    assert 12 <= len(dev) <= 20 and {q.category for q in dev} >= {"single_fact", "unanswerable", "conflict"}
    assert sum(not q.answerable for q in dev) >= 5  # enough negatives to calibrate on


def test_every_gold_quote_occurs_verbatim_in_the_extracted_corpus(bm, entries):
    problems = runner.validate(bm, entries)
    assert problems == [], "\n".join(problems)


def test_corpus_has_all_four_formats_and_page_numbers_for_pdfs(entries):
    assert {Path(e["path"]).suffix for e in entries} == {".md", ".txt", ".docx", ".pdf"}
    text = runner.extract_corpus_text(entries)
    assert [pg for pg, _ in text["paper_sparse_attention.pdf"]] == [1, 2, 3, 4] and [pg for pg, _ in text["db_scaling.pdf"]] == [1, 2, 3]
    assert all(pg is None for pg, _ in text["ml_optimization.md"])


def test_corpus_is_ascii_and_fictional_text_only():
    for p in SRC.glob("*.src"):
        p.read_text(encoding="utf-8").encode("ascii")  # raises on any non-ASCII character (PDF writer and quotes rely on it)


def test_corpus_build_is_deterministic(tmp_path):
    a = corpus.build_corpus(SRC, tmp_path / "a")
    b = corpus.build_corpus(SRC, tmp_path / "b")
    plain = [(x["file"], x["sha256"]) for x in a if not x["file"].endswith(".docx")]  # docx embeds timestamps
    assert plain == [(x["file"], x["sha256"]) for x in b if not x["file"].endswith(".docx")]


def test_unanswerable_questions_are_not_answered_by_any_document(bm, entries):
    """Guard against an accidental leak: key terms of each unanswerable question must not appear together in one document."""
    text = {n: " ".join(t for _, t in secs).lower() for n, secs in runner.extract_corpus_text(entries).items()}
    traps = {"U01": ["convolutional"], "U02": ["enterprise"], "U03": ["quality assurance"], "U04": ["batch size"], "U05": ["gpu model", "nvidia"], "U06": ["population"],
             "U07": ["mysql"], "U08": ["epochs"], "U10": ["piano practice starts", "piano lesson"], "U11": ["cipher"], "U12": ["cloud computing"]}
    for qid, needles in traps.items():
        for doc, t in text.items():
            if qid == "U04" and doc == "ml_optimization.md":
                continue  # the labs' batch size exists, but it is about the course labs, not the paper
            if qid == "U08" and doc in ("ml_optimization.md", "ml_regularization.txt", "ml_evaluation_metrics.docx"):
                continue  # other documents discuss epochs for other models
            assert not any(n in t for n in needles), f"{qid}: {needles} found in {doc}"


def test_validator_flags_bad_labels():
    docs = {"a.md": [(None, "The quick brown fox jumps over the lazy dog near the river bank.")], "b.pdf": [(1, "Page one text here about sparrows."), (2, "Page two mentions otters swimming.")]}
    good = Question(id="G", category="single_fact", question="q?", reference_answer="a", keypoints=[["fox"]], spans=[{"doc": "a.md", "quote": "quick brown fox jumps over"}])
    assert validate_benchmark(Benchmark(questions=[good]), docs) == []
    def variant(qid, span):
        return Question(id=qid, category="single_fact", question="q?", reference_answer="a", keypoints=[["fox"]], spans=[span])

    bad_quote = variant("B1", {"doc": "a.md", "quote": "quick brown cat jumps over"})
    bad_page = variant("B2", {"doc": "b.pdf", "quote": "Page two mentions otters", "page": 1})
    bad_doc = variant("B3", {"doc": "c.md", "quote": "something quite different here"})
    short = variant("B4", {"doc": "a.md", "quote": "quick brown fox"})
    msgs = validate_benchmark(Benchmark(questions=[bad_quote, bad_page, bad_doc, short]), docs)
    assert len(msgs) == 4 and "not found verbatim" in msgs[0] and "not on page 1" in msgs[1] and "unknown document" in msgs[2] and "too short" in msgs[3]


@pytest.mark.parametrize("kw", [
    dict(answerable=True),  # answerable without keypoints/spans
    dict(category="unanswerable", answerable=False, keypoints=[["x"]]),
    dict(category="conflict"),  # conflict without a conflict block
    dict(category="single_fact", answerable=False),
])
def test_question_schema_rejects_inconsistent_labels(kw):
    base = dict(id="Z", category="single_fact", question="q?", reference_answer="a", keypoints=[["k"]], spans=[{"doc": "a.md", "quote": "four words in quote"}])
    if kw.get("answerable") is True and "category" not in kw:
        base.pop("keypoints")
    with pytest.raises(ValueError):  # pydantic.ValidationError
        Question(**{**base, **kw})


def test_load_benchmark_rejects_duplicates_and_bad_files(tmp_path):
    q = {"id": "X", "category": "unanswerable", "question": "q?", "answerable": False, "reference_answer": "n/a"}
    p = tmp_path / "b.yaml"
    p.write_text(json.dumps({"questions": [q, q]}), encoding="utf-8")
    with pytest.raises(ConfigError, match="duplicate"):
        load_benchmark(p)
    p.write_text("questions: [", encoding="utf-8")
    with pytest.raises(ConfigError):
        load_benchmark(p)
    assert bm_select_ok()


def bm_select_ok():
    b = load_benchmark(BM_PATH)
    return len(b.select("dev")) < len(b.select("all")) and [q.id for q in b.select("all", "SF01, CF01")] == ["SF01", "CF01"] and len(file_sha256(BM_PATH)) == 64


# ---- end to end -------------------------------------------------------------------------------------------------------------------
class OracleLLM:
    """Answers from the gold labels: quotes the passages that cover the gold spans, abstains on unanswerable questions."""

    model = "oracle"

    def __init__(self, bm):
        self.by_question = {q.question: q for q in bm.questions}
        self.calls = 0

    def chat_json(self, messages, schema):
        self.calls += 1
        user = messages[-1]["content"]
        q = self.by_question[user.rsplit("Question: ", 1)[1].strip()]
        passages = re.findall(r"\[S(\d+)\] \([^)]*\)\n(.*?)(?=\n\n\[S\d+\]|\n\nQuestion:)", user, flags=re.S)
        if not q.answerable:
            data = {"status": "insufficient", "answer": "The passages do not say.", "conflict": None}
        else:
            sentences, seen = [], set()
            for span in q.spans:
                hit = next((n for n, t in passages if metrics.covers(t, span.quote)), None)
                if hit and span.quote not in seen:
                    seen.add(span.quote)
                    sentences.append(f"{span.quote[0].upper()}{span.quote[1:]}. [S{hit}]")
            if not sentences:
                data = {"status": "insufficient", "answer": "The passages do not say.", "conflict": None}
            else:
                data = {"status": "conflict" if q.conflict else "answered", "answer": " ".join(sentences),
                        "conflict": "The documents disagree about this value." if q.conflict else None}
        return LLMResult(data=data, raw=json.dumps(data), prompt_tokens=100, completion_tokens=20, seconds=0.0)

    def runtime_info(self):
        return {"model": "oracle", "ollama_version": "0", "model_digest": "x", "options": {}, "think": False}

    def health(self):
        return {"reachable": True, "model_present": True, "version": "0", "error": None}


@pytest.fixture(scope="module")
def harness(bm, entries, tmp_path_factory):
    root = tmp_path_factory.mktemp("harness")
    main = load_settings(env={"PKB_DATA_DIR": str(root / "data"), "PKB_EMBEDDING_BACKEND": "hashing", "PKB_VECTOR_BACKEND": "memory",
                              "PKB_RERANKER_BACKEND": "none", "PKB_LOG_DIR": str(root / "logs")}, use_dotenv=False, toml_path=root / "none.toml")
    svc = build_services(runner.eval_settings(main), llm=OracleLLM(bm), embedder=HashingEmbedder(), store=InMemoryVectorStore(),
                         reranker=LexicalReranker(), db=Database(":memory:"), start_worker=False, calibration_path=main.calibration_path)
    report = runner.ingest_corpus(svc, entries, progress=lambda m: None)
    runner.calibrate(svc, bm, runner.docs_by_id(svc), split="dev", save_to=main.calibration_path)  # the experiment uses calibrated thresholds
    yield main, svc, report
    svc.manager.shutdown()
    svc.db.close()


def test_ingestion_report_records_timing_and_chunks(harness, entries):
    _, svc, report = harness
    assert report["failed"] == 0 and len(report["documents"]) == len(entries) == 14
    assert all(d["status"] == "indexed" and d["chunks"] >= 1 and d["seconds"] is not None for d in report["documents"])
    assert report["total_seconds"] > 0 and report["fingerprint"] == svc.ingestion.fingerprint
    again = runner.ingest_corpus(svc, entries, progress=lambda m: None)  # idempotent: nothing is re-ingested
    assert all(d["reused"] for d in again["documents"]) and svc.db.stats()["documents"] == 14
    assert svc.ingestion.check_index()["ok"]


def test_pdf_chunks_carry_real_page_numbers(harness):
    _, svc, _ = harness
    doc = next(d for d in svc.db.list_documents() if d["name"] == "paper_sparse_attention.pdf")
    assert doc["page_count"] == 4 and sorted({p["page"] for p in svc.db.list_passages(doc["id"])}) == [1, 2, 3, 4]


def test_require_indexed_detects_missing_documents(harness, entries, tmp_path):
    _, svc, _ = harness
    assert len(runner.require_indexed(svc, entries)) == 14
    other = build_services(runner.eval_settings(harness[0]), llm=FakeLLM(), embedder=HashingEmbedder(), store=InMemoryVectorStore(), reranker=None,
                           db=Database(":memory:"), start_worker=False)
    with pytest.raises(ConfigError, match="eval ingest"):
        runner.require_indexed(other, entries)
    other.db.close()


def test_calibration_runs_on_the_dev_split_and_is_saved(harness, bm, tmp_path):
    main, svc, _ = harness
    names = runner.docs_by_id(svc)
    th = runner.calibrate(svc, bm, names, split="dev", save_to=tmp_path / "calibration.json")
    assert th.calibrated and th.info["n_questions"] == len(bm.select("dev")) and th.info["split"] == "dev"
    assert 0 <= th.t_low <= th.t_high and (tmp_path / "calibration.json").is_file()
    from pkb.assessment import Thresholds

    assert Thresholds.load(tmp_path / "calibration.json", reranker=svc.reranker.name, embedder=svc.embedder.fingerprint).calibrated


def test_full_experiment_over_all_arms(harness, bm, entries):
    main, svc, report = harness
    s = runner.run_experiment(main, svc, bm, entries, arms=["A0", "A1", "A2", "A3"], split="test", repeats=2, label="oracle test", bm_path=BM_PATH,
                              ingestion_report=report, run_id="exp-test", progress=lambda m: None)
    n_test = len(bm.select("test"))
    assert s["n_questions"] == n_test and s["repeats"] == 2 and set(s["arms"]) == {"A0", "A1", "A2", "A3"} and s["complete"]
    for a in s["arms"].values():
        assert a["n_records"] == n_test * 2
        m = a["metrics"]
        assert m["failure_rate"]["value"] == 0.0 and m["reproducibility"]["value"] == 1.0  # the oracle is deterministic
        assert m["recall@10"]["value"] >= m["recall@1"]["value"] and 0 <= m["mrr"]["value"] <= 1
        assert m["abstention_recall"]["value"] == 1.0  # the oracle abstains on every unanswerable question
        assert m["citation_validity"]["value"] == 1.0
    a3 = s["arms"]["A3"]["metrics"]
    assert a3["correctness"]["value"] > 0.4 and a3["citation_precision"]["value"] > 0.8 and a3["faithfulness"]["value"] == 1.0
    assert a3["hallucination_rate"]["value"] == 0.0 and a3["unsupported_rate"]["value"] == 0.0
    assert a3["conflict_surfaced"]["n"] == len([q for q in bm.select("test") if q.conflict]) * 2
    # the arms differ in retrieval quality, which is what the ablation measures
    assert s["arms"]["A2"]["metrics"]["mrr"]["value"] >= s["arms"]["A0"]["metrics"]["mrr"]["value"] - 0.15
    env = s["environment"]
    assert env["llm"]["model"] == "oracle" and env["generation_options"]["seed"] == 42 and env["benchmark_sha256"] == file_sha256(BM_PATH)
    assert env["versions"]["prompt"] and env["thresholds"]["calibrated"] in (True, False) and "resources" in s and s["ingestion"]["failed"] == 0
    assert s["config"]["settings"]["fingerprint"] == svc.ingestion.fingerprint
    # persisted, listed, loadable, and resumable
    listed = runs.list_runs(main.eval_runs_dir)
    assert listed[0]["run_id"] == "exp-test" and listed[0]["arms"] == ["A0", "A1", "A2", "A3"]
    assert runs.load_run(main.eval_runs_dir, "exp-test")["label"] == "oracle test"
    lines = (main.eval_runs_dir / "exp-test" / "results.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == n_test * 2 * 4
    calls_before = svc.llm.calls
    runner.run_experiment(main, svc, bm, entries, arms=["A0", "A1", "A2", "A3"], split="test", repeats=2, bm_path=BM_PATH, run_id="exp-test", progress=lambda m: None)
    assert svc.llm.calls - calls_before <= 1  # only the warm-up call: every measured run was resumed from disk


def test_run_validation_and_unsafe_run_ids(harness, bm, entries):
    main, svc, _ = harness
    with pytest.raises(ConfigError):
        runner.run_experiment(main, svc, bm, entries, arms=["A9"])
    with pytest.raises(ConfigError):
        runner.run_experiment(main, svc, bm, entries, arms=["A0"], only="NOPE")
    from pkb.errors import NotFound

    for bad in ("../etc", "a/b", ""):
        with pytest.raises(NotFound):
            runs.load_run(main.eval_runs_dir, bad)


def test_judge_can_be_enabled(harness, bm, entries):
    main, svc, _ = harness
    orig = svc.llm.chat_json

    def routed(messages, schema):
        if "strict evaluator" in messages[0]["content"]:
            return LLMResult(data={"faithful": True, "relevant": True, "unsupported_claims": []}, raw="{}")
        return orig(messages, schema)

    svc.llm.chat_json = routed
    try:
        s = runner.run_experiment(main, svc, bm, entries, arms=["A3"], split="test", only="SF04,SF05,U06", use_judge=True, run_id="exp-judge", progress=lambda m: None)
    finally:
        svc.llm.chat_json = orig
    m = s["arms"]["A3"]["metrics"]
    assert m["judge_faithful"]["n"] >= 1 and m["judge_faithful"]["value"] == 1.0 and m["judge_failed"]["value"] == 0.0


def test_resume_survives_a_truncated_last_line(harness, bm, entries):
    main, svc, report = harness
    only = ",".join(q.id for q in bm.select("test")[:3])
    kw = dict(arms=["A1"], split="test", only=only, bm_path=BM_PATH, ingestion_report=report, run_id="exp-resume", progress=lambda m: None)
    first = runner.run_experiment(main, svc, bm, entries, **kw)
    path = main.eval_runs_dir / "exp-resume" / "results.jsonl"
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3
    path.write_text("\n".join(lines[:2]) + "\n" + lines[2][:25], encoding="utf-8")  # killed mid-write
    again = runner.run_experiment(main, svc, bm, entries, **kw)
    assert again["arms"]["A1"]["n_records"] == 3 == first["arms"]["A1"]["n_records"]
    assert len(path.read_text(encoding="utf-8").splitlines()) == 3  # the partial line was replaced, not left to corrupt the next record
