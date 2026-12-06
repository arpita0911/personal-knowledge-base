"""Evaluation metrics, calibration, judge, MLflow wrapper and resource sampler: pure logic with synthetic records."""

import sys
import types

import pytest

from pkb.evaluation import metrics as M
from pkb.evaluation.benchmark import Question, Span
from pkb.evaluation.calibrate import DevPoint, evaluate, fit_thresholds
from pkb.evaluation.tracking import Tracker, flat_metrics, flatten
from pkb.evaluation.resources import ResourceSampler

DOCS = {"d1": "a.md", "d2": "b.md"}


def passage(doc, text, cid=None):
    return {"document_id": doc, "excerpt": text, "chunk_id": cid or f"{doc}:{abs(hash(text)) % 999}"}


GOLD = Span(doc="a.md", quote="The default learning rate is 0.01 for plain gradient descent")


# ---- statistics ------------------------------------------------------------------------------------------------------
def test_wilson_known_values():
    lo, hi = M.wilson(5, 10)
    assert (lo, hi) == pytest.approx((0.2366, 0.7634), abs=1e-3)
    assert M.wilson(0, 0) == (None, None) and M.wilson(10, 10)[1] == pytest.approx(1.0)


def test_percentile_matches_linear_interpolation():
    assert M.percentile([1, 2, 3, 4], 50) == 2.5 and M.percentile([5], 95) == 5 and M.percentile([], 50) is None
    assert M.percentile([10, 20, 30, 40, 50], 95) == pytest.approx(48.0)


def test_rate_and_mean_shapes():
    r = M.rate(3, 4)
    assert (r["value"], r["n"], r["k"]) == (0.75, 4, 3) and r["lo"] < 0.75 < r["hi"]
    assert M.rate(0, 0)["value"] is None and M.mean([])["value"] is None and M.mean([1, None, 3])["value"] == 2


# ---- retrieval --------------------------------------------------------------------------------------------------------
def test_covers_exact_partial_and_unrelated():
    assert M.covers("Notes. The default learning rate is 0.01 for plain gradient descent and 0.001 for Adam.", GOLD.quote)
    assert M.covers("learning rate default 0.01 plain gradient descent for the is the", GOLD.quote)  # token containment
    assert not M.covers("Pasta needs salted water and olive oil.", GOLD.quote)
    assert M.covers("THE   DEFAULT learning\nrate is 0.01 for plain gradient descent", GOLD.quote)  # case/whitespace insensitive


def test_retrieval_metrics_rank_sensitive():
    spans = [GOLD, Span(doc="b.md", quote="Momentum helps the optimiser move through narrow valleys")]
    top = [passage("d1", "unrelated text about pasta"), passage("d1", GOLD.quote + " and more"), passage("d2", "Momentum helps the optimiser move through narrow valleys and damps oscillations")]
    m = M.retrieval_metrics(top, spans, DOCS)
    assert m["recall@1"] == 0.0 and m["recall@3"] == 1.0 and m["mrr"] == pytest.approx(0.5)
    assert 0 < m["ndcg@10"] < 1
    best = M.retrieval_metrics([top[1], top[2]], spans, DOCS)
    assert best["mrr"] == 1.0 and best["ndcg@10"] == pytest.approx(1.0) and best["recall@1"] == 0.5
    assert M.retrieval_metrics([], spans, DOCS) == {"recall@1": 0.0, "recall@3": 0.0, "recall@5": 0.0, "recall@10": 0.0, "mrr": 0.0, "ndcg@10": 0.0}


def test_a_chunk_from_the_wrong_document_does_not_count():
    assert M.retrieval_metrics([passage("d2", GOLD.quote)], [GOLD], DOCS)["mrr"] == 0.0


# ---- generation -----------------------------------------------------------------------------------------------------------
def test_keypoints_all_groups_with_alternatives():
    kp = [["0.001"], ["adam", "momentum"]]
    assert M.keypoints_present("The Adam default is 0.001.", kp)
    assert not M.keypoints_present("The Adam default is 0.01.", kp)
    assert not M.keypoints_present("anything", [])
    assert M.keypoints_present("About 1,200 samples", [["1200"]])  # thousands separators


def test_faithfulness_counts_supported_claim_sentences():
    ctx = [passage("d1", "The default learning rate is 0.01 for plain gradient descent and 0.001 for Adam.")]
    sup, claims = M.faithfulness("The default learning rate is 0.01 for plain gradient descent [1]. Adam always wins on every benchmark task [1].", ctx)
    assert (sup, claims) == (1, 2)
    sup2, claims2 = M.faithfulness("The passages do not say. Yes.", ctx)
    assert claims2 == 0  # hedges and short sentences are not claims
    assert M.faithfulness("The default learning rate is 0.05 for plain gradient descent.", ctx) == (0, 1)  # number must occur


def test_citation_quality():
    cits = [passage("d1", GOLD.quote), passage("d1", "Irrelevant pasta text about salted water")]
    assert M.citation_quality(cits, [GOLD], DOCS) == (1, 2, 1, 1)
    assert M.citation_quality([], [GOLD], DOCS) == (0, 0, 0, 1)


def make_q(**kw):
    base = dict(id="Q", category="single_fact", question="What is the default learning rate?", reference_answer="0.01",
                keypoints=[["0.01"]], spans=[GOLD])
    base.update(kw)
    return Question(**base)


def result(status="answered", answer="The default learning rate is 0.01 for plain gradient descent. [1]", citations=None, retrieved=None, **kw):
    cits = [passage("d1", GOLD.quote)] if citations is None else citations
    return {"status": status, "answer": answer, "citations": cits, "retrieved": retrieved if retrieved is not None else cits,
            "timings_ms": {"retrieve": 5, "generate": 100, "total": 110}, "verification": {"markers": 1, "invalid_markers": 0, "removed": 0, "enforced": True},
            "assessment": {"verdict": "sufficient"}, **kw}


def test_score_answerable_correct_and_incorrect():
    q = make_q()
    ok = M.score_question(q, result(), {"recall@5": 1.0, "mrr": 1.0, "ndcg@10": 1.0}, DOCS)
    assert ok["correct"] and ok["supported_claims"] == ok["claims"] == 1 and ok["cit_relevant"] == 1 and ok["recall@5"] == 1.0
    wrong = M.score_question(q, result(answer="The default learning rate is 0.05 for plain gradient descent. [1]"), None, DOCS)
    assert not wrong["correct"] and wrong["supported_claims"] == 0
    refused = M.score_question(q, result(status="insufficient", answer="I couldn't find enough evidence", citations=[]), None, DOCS)
    assert not refused["correct"] and refused["abstained"]  # a false abstention
    failed = M.score_question(q, result(status="error", answer="", citations=[]), None, DOCS)
    assert failed["errored"] and not failed["correct"]


def test_score_unanswerable():
    q = Question(id="U", category="unanswerable", question="What is the enterprise limit?", answerable=False, reference_answer="Not stated.")
    assert M.score_question(q, result(status="insufficient", answer="no", citations=[]), None, DOCS)["correct"]
    bad = M.score_question(q, result(), None, DOCS)
    assert not bad["correct"] and bad["hallucinated"]


def test_score_conflict_requires_status_and_two_documents():
    from pkb.evaluation.benchmark import Conflict

    q = make_q(category="conflict", conflict=Conflict(docs=["a.md", "b.md"], values=["100", "200"]), keypoints=[["100"], ["200"]],
               spans=[Span(doc="a.md", quote="The limit is 100 requests per minute"), Span(doc="b.md", quote="The limit is 200 requests per minute")])
    cits = [passage("d1", "The limit is 100 requests per minute"), passage("d2", "The limit is 200 requests per minute")]
    good = M.score_question(q, result(status="conflict", answer="One says 100 [1], the other 200 [2].", citations=cits), None, DOCS)
    assert good["conflict_handled"] and good["conflict_surfaced"] and good["correct"]
    silent = M.score_question(q, result(status="answered", answer="The limit is 200 requests per minute [2].", citations=cits[1:]), None, DOCS)
    assert not silent["conflict_surfaced"] and not silent["conflict_handled"]
    both_but_not_flagged = M.score_question(q, result(status="answered", answer="100 or 200 requests per minute", citations=cits), None, DOCS)
    assert both_but_not_flagged["conflict_surfaced"] and not both_but_not_flagged["conflict_handled"]


def test_aggregate_computes_every_headline_metric():
    q = make_q()
    unans = Question(id="U", category="unanswerable", question="?", answerable=False, reference_answer="n/a")
    retr = {"recall@1": 1.0, "recall@3": 1.0, "recall@5": 1.0, "recall@10": 1.0, "mrr": 1.0, "ndcg@10": 1.0}
    recs = [M.score_question(q, result(), retr, DOCS), M.score_question(q, result(status="insufficient", answer="x", citations=[]), retr, DOCS),
            M.score_question(unans, result(status="insufficient", answer="x", citations=[]), None, DOCS), M.score_question(unans, result(), None, DOCS)]
    a = M.aggregate(recs)
    m = a["metrics"]
    assert m["correctness"]["k"] == 1 and m["correctness"]["n"] == 2 and m["correctness_overall"]["n"] == 4
    assert m["abstention_precision"]["value"] == pytest.approx(0.5)  # 2 abstentions: 1 on an unanswerable question
    assert m["abstention_recall"]["value"] == 0.5 and m["false_abstention"]["value"] == 0.5 and m["hallucination_rate"]["value"] == 0.5
    assert m["recall@5"]["value"] == 1.0 and m["mrr"]["value"] == 1.0 and m["failure_rate"]["value"] == 0.0
    assert m["latency_total_p50_ms"]["value"] == 110 and a["by_category"]["unanswerable"]["correctness"]["value"] == 0.5
    assert m["citation_validity"]["value"] == 1.0 and m["faithfulness"]["value"] == 1.0


def test_aggregate_handles_empty_denominators():
    m = M.aggregate([])["metrics"]
    assert m["correctness"]["value"] is None and m["mrr"]["value"] is None and m["latency_total_p95_ms"]["value"] is None


def test_reproducibility_counts_only_repeated_questions():
    runs = {"0|Q1": {"status": "answered", "answer": "a"}, "1|Q1": {"status": "answered", "answer": "a"},
            "0|Q2": {"status": "answered", "answer": "a"}, "1|Q2": {"status": "answered", "answer": "b"}, "0|Q3": {"status": "answered", "answer": "z"}}
    r = M.reproducibility(runs)
    assert (r["k"], r["n"]) == (1, 2)


# ---- calibration ---------------------------------------------------------------------------------------------------------------
def pts(pos, neg):
    return [DevPoint(f"p{i}", r, c, True) for i, (r, c) in enumerate(pos)] + [DevPoint(f"n{i}", r, c, False) for i, (r, c) in enumerate(neg)]


def test_fit_separates_positives_from_negatives():
    points = pts([(0.9, 0.9), (0.8, 0.8), (0.7, 0.9), (0.85, 0.7), (0.75, 0.85), (0.95, 1.0)],
                 [(0.1, 0.2), (0.15, 0.3), (0.05, 0.1), (0.2, 0.2), (0.3, 0.9), (0.12, 0.4)])
    th = fit_thresholds(points, info={"split": "dev"})
    assert th.calibrated and 0.3 < th.t_low < 0.7 and th.t_high >= th.t_low and th.c_high >= th.c_low
    e = evaluate(points, th.t_low, th.c_low)
    assert e["balanced_accuracy"] == pytest.approx(1.0) and th.info["balanced_accuracy"] == pytest.approx(1.0)
    assert th.info["n_positive"] == 6 and th.info["n_negative"] == 6 and "warning" not in th.info
    assert th.t_high == pytest.approx(0.775, abs=0.02)  # 25th percentile of positive relevance


def test_fit_warns_about_small_dev_sets_and_missing_classes():
    small = fit_thresholds(pts([(0.9, 0.9)] * 3, [(0.1, 0.1)] * 3))
    assert small.calibrated and "rough" in small.info["warning"]
    none = fit_thresholds(pts([(0.9, 0.9)] * 6, []))
    assert not none.calibrated and "default" in none.info["warning"]


def test_fit_prefers_keeping_answerable_questions_on_ties():
    # a coverage-only signal separates the classes; relevance is uninformative: the fit must not drop positives needlessly
    points = pts([(0.5, 0.9)] * 6, [(0.5, 0.1)] * 6)
    th = fit_thresholds(points)
    assert evaluate(points, th.t_low, th.c_low)["tnr"] == 1.0


# ---- judge --------------------------------------------------------------------------------------------------------------------
def test_judge_parses_and_tolerates_failures():
    from conftest import FakeLLM
    from pkb.errors import LLMUnavailable
    from pkb.evaluation.judge import aggregate_judgements, judge_answer

    llm = FakeLLM({"faithful": True, "relevant": False, "unsupported_claims": ["x"]}, {"nonsense": 1}, LLMUnavailable("down"))
    a = judge_answer(llm, "q", ["p"], "an answer")
    assert a == {"faithful": True, "relevant": False, "unsupported_claims": ["x"]}
    assert judge_answer(llm, "q", ["p"], "an answer") is None and judge_answer(llm, "q", ["p"], "an answer") is None
    assert judge_answer(llm, "q", ["p"], "  ") is None and len(llm.calls) == 3  # an empty answer is not sent to the judge
    agg = aggregate_judgements([a, None])
    assert agg["judge_faithful"]["n"] == 1 and agg["judge_failed"]["value"] == 0.5


# ---- MLflow wrapper (against a fake module) -----------------------------------------------------------------------------------
class FakeMlflow(types.SimpleNamespace):
    def __init__(self):
        super().__init__(calls=[])

    def set_tracking_uri(self, u):
        self.calls.append(("uri", u))

    def get_experiment_by_name(self, n):
        return None

    def create_experiment(self, n, artifact_location=None):
        self.calls.append(("create", n, artifact_location is not None))

    def set_experiment(self, n):
        self.calls.append(("experiment", n))

    def start_run(self, run_name=None):
        self.calls.append(("start", run_name))
        outer = self

        class Ctx:
            def __enter__(s):
                return s

            def __exit__(s, *a):
                outer.calls.append(("end",))

        return Ctx()

    def log_params(self, p):
        self.calls.append(("params", p))

    def set_tags(self, t):
        self.calls.append(("tags", t))

    def log_metrics(self, m):
        self.calls.append(("metrics", m))

    def log_artifact(self, p):
        self.calls.append(("artifact", p))


def test_tracker_logs_params_metrics_and_artifacts(monkeypatch, tmp_path):
    fake = FakeMlflow()
    monkeypatch.setitem(sys.modules, "mlflow", fake)
    t = Tracker("sqlite:///x.db", "exp", tmp_path / "art")
    assert t.available
    art = tmp_path / "r.jsonl"
    art.write_text("{}", encoding="utf-8")
    with t.run("arm-A3", {"arm": "A3", "settings": {"chunk": 900}}, {"k": "v"}):
        t.log_metrics({"recall@5": {"value": 0.5}, "mrr": {"value": None}, "failure_rate": 0.0})
        t.log_artifact(art)
    kinds = [c[0] for c in fake.calls]
    assert kinds == ["uri", "create", "experiment", "start", "params", "tags", "metrics", "artifact", "end"]
    params = next(c[1] for c in fake.calls if c[0] == "params")
    assert params == {"arm": "A3", "settings.chunk": "900"}
    assert next(c[1] for c in fake.calls if c[0] == "metrics") == {"recall_at_5": 0.5, "failure_rate": 0.0}  # undefined metrics are skipped


def test_tracker_degrades_without_mlflow_or_when_it_fails(monkeypatch, tmp_path):
    monkeypatch.setitem(sys.modules, "mlflow", None)  # import raises ImportError
    t = Tracker("sqlite:///x.db", "exp")
    assert not t.available and "not installed" in t.error
    with t.run("x", {}):
        t.log_metrics({"a": 1})  # no-ops, no crash
    broken = FakeMlflow()
    broken.log_metrics = lambda m: (_ for _ in ()).throw(RuntimeError("store locked"))
    monkeypatch.setitem(sys.modules, "mlflow", broken)
    t2 = Tracker("sqlite:///x.db", "exp")
    with t2.run("x", {"a": 1}):
        t2.log_metrics({"a": 1})  # logged as a warning only


def test_flatten_and_flat_metrics_helpers():
    assert flatten({"a": {"b": 1, "c": {"d": "x" * 600}}})["a.c.d"] == "x" * 480
    assert flat_metrics({"recall@1": {"value": 1}, "bad": {"value": None}, "n": 2}) == {"recall_at_1": 1.0, "n": 2.0}


# ---- resource sampler ------------------------------------------------------------------------------------------------------------
def test_resource_sampler_collects_and_summarises(monkeypatch):
    monkeypatch.setattr("pkb.evaluation.resources.gpu_memory_mb", lambda: 1234.0)
    with ResourceSampler(interval=0.01) as rs:
        pass
    s = rs.summary()
    assert s["samples"] >= 1 and s["gpu_memory_mb"]["peak"] == 1234.0
    if rs._psutil:
        assert s["app_rss_mb"]["peak"] > 0


def test_false_abstention_is_capped_even_when_it_costs_refusals():
    # one answerable question looks as weak as the unsupported ones; the cap (>= 90% kept) must not sacrifice good questions for it
    pos = [(0.9, 0.9)] * 9 + [(0.12, 0.3)]
    neg = [(0.1, 0.2), (0.15, 0.25), (0.2, 0.3), (0.13, 0.2), (0.11, 0.2), (0.14, 0.3)]
    points = pts(pos, neg)
    capped = fit_thresholds(points, min_keep=0.9)
    assert evaluate(points, capped.t_low, capped.c_low)["tnr"] >= 0.9 and capped.info["cap_satisfied"]
    strict = fit_thresholds(points, min_keep=1.0)
    assert evaluate(points, strict.t_low, strict.c_low)["tnr"] == 1.0
    assert evaluate(points, capped.t_low, capped.c_low)["tpr"] >= evaluate(points, strict.t_low, strict.c_low)["tpr"]  # a looser cap refuses at least as many


def test_cap_infeasible_falls_back_to_balanced_accuracy():
    points = pts([(0.2, 0.5)] * 5, [(0.2, 0.5)] * 5)  # indistinguishable: nothing can satisfy a cap while refusing anything
    th = fit_thresholds(points, min_keep=0.99)
    assert th.calibrated and th.info["min_keep"] == 0.99
