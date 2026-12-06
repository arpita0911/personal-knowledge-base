"""Retrieval: reciprocal rank fusion, dense vs hybrid vs reranked, filters, vector stores, embedders, rerankers, FTS queries."""

import numpy as np
import pytest

from conftest import COOKING, DATABASES, LEARNING, ingest_text
from pkb.db import fts_query
from pkb.embeddings import HashingEmbedder, cosine
from pkb.rerank import LexicalReranker
from pkb.retrieval import rrf_fuse
from pkb.vectorstore import ChromaVectorStore, InMemoryVectorStore


# ---- fusion ----------------------------------------------------------------------------------------------------------
def test_rrf_scores_and_ranks():
    fused = rrf_fuse({"dense": ["a", "b", "c"], "sparse": ["c", "a", "d"]}, k=60)
    ids = [i for i, _, _ in fused]
    assert ids[:2] == ["a", "c"] and set(ids) == {"a", "b", "c", "d"}
    score_a = next(s for i, s, _ in fused if i == "a")
    assert score_a == pytest.approx(1 / 61 + 1 / 62)
    assert dict((i, r) for i, _, r in fused)["c"] == {"dense": 3, "sparse": 1}


def test_rrf_is_deterministic_on_ties():
    a = rrf_fuse({"x": ["p", "q"], "y": ["q", "p"]})
    b = rrf_fuse({"y": ["q", "p"], "x": ["p", "q"]})
    assert [i for i, _, _ in a] == [i for i, _, _ in b]


def test_rrf_empty():
    assert rrf_fuse({"dense": [], "sparse": []}) == []


# ---- FTS query construction -----------------------------------------------------------------------------------------------
def test_fts_query_drops_stopwords_and_quotes_terms():
    assert fts_query("What is the learning rate?") == '"learning" OR "rate"'
    assert fts_query("C++ (v2.5)") == '"v2.5"'
    assert fts_query("the of and") == ""
    assert fts_query('weird "quote" OR AND NEAR(x)') == '"weird" OR "quote" OR "near"'  # operators are neutralised, never interpreted


def test_fts_query_never_produces_syntax_errors(make_services):
    svc = make_services()
    ingest_text(svc, "a.md", LEARNING)
    for q in ['"', "*", "AND OR NOT", "learning rate)", "a:b", "NEAR(", "-", "learning^2", "SELECT * FROM chunks;--"]:
        svc.db.sparse_search(q, 5)  # must not raise


# ---- retrieval modes -----------------------------------------------------------------------------------------------------
@pytest.fixture
def lib(make_services):
    svc = make_services()
    for name, text in (("opt.md", LEARNING), ("db.md", DATABASES), ("pasta.txt", COOKING)):
        ingest_text(svc, name, text)
    return svc


def test_dense_and_hybrid_find_the_right_passage(lib):
    for mode in ("dense", "hybrid"):
        res = lib.retriever.retrieve("what does a transaction guarantee atomic", mode=mode)
        assert res.passages and "atomic" in res.passages[0].text and res.mode == mode
    dense = lib.retriever.retrieve("momentum coefficient", mode="dense")
    hybrid = lib.retriever.retrieve("momentum coefficient", mode="hybrid")
    assert "dense" in dense.passages[0].scores and "sparse" not in dense.passages[0].scores
    assert {"dense", "rrf"} <= set(hybrid.passages[0].scores) and "sparse" in hybrid.timings_ms and "sparse" not in dense.timings_ms


def test_hybrid_recovers_an_exact_term_that_the_dense_model_misses(make_services):
    """A rare identifier has no semantic neighbours: BM25 finds it, a (hashing) dense model ranks it by overlap only."""
    svc = make_services()
    ingest_text(svc, "ids.md", "# Error codes\n\nError code E4711 means the upload quota was exceeded.\n\nError code E1200 means the session expired.\n")
    ingest_text(svc, "filler.md", "# Notes\n\n" + " ".join(f"General remark number {i} about error handling and quotas in services." for i in range(30)))
    hybrid = svc.retriever.retrieve("E4711", mode="hybrid")
    assert "E4711" in hybrid.passages[0].text and hybrid.passages[0].ranks.get("sparse") == 1


def test_reranking_reorders_by_the_reranker_score(lib):
    res = lib.retriever.retrieve("momentum coefficient typical", mode="hybrid", rerank=True)
    assert res.reranked and all("rerank" in p.scores for p in res.passages)
    scores = [p.scores["rerank"] for p in res.passages]
    assert scores == sorted(scores, reverse=True) and "momentum" in res.passages[0].text.lower()


def test_rerank_is_skipped_without_a_reranker(make_services):
    svc = make_services(reranker=None)
    ingest_text(svc, "a.md", LEARNING)
    res = svc.retriever.retrieve("learning rate", mode="hybrid", rerank=True)
    assert not res.reranked and res.passages


def test_final_k_and_candidate_counts(lib):
    res = lib.retriever.retrieve("learning rate momentum transactions pasta", mode="hybrid", final_k=2)
    assert len(res.passages) == 2 and res.candidates >= 2


def test_document_scope_and_empty_scope(lib):
    docs = {d["name"]: d["id"] for d in lib.db.list_documents()}
    res = lib.retriever.retrieve("learning rate momentum atomic pasta", mode="hybrid", document_ids=[docs["db.md"]])
    assert {p.document_id for p in res.passages} == {docs["db.md"]}
    assert lib.retriever.retrieve("anything", document_ids=[]).passages == []


def test_empty_index_returns_nothing(make_services):
    assert make_services().retriever.retrieve("anything at all").passages == []


# ---- vector stores ---------------------------------------------------------------------------------------------------------
def test_in_memory_store_contract():
    s = InMemoryVectorStore()
    e = HashingEmbedder()
    vecs = e.embed_documents(["alpha beta", "gamma delta", "alpha gamma"])
    s.upsert(["a", "b", "c"], vecs, [{"document_id": "d1"}, {"document_id": "d2"}, {"document_id": "d1"}])
    top = s.query(e.embed_query("alpha beta"), 2)
    assert top[0][0] == "a" and top[0][1] == pytest.approx(1.0, abs=1e-5) and len(top) == 2
    assert [i for i, _ in s.query(e.embed_query("alpha"), 5, ["d2"])] == ["b"]
    assert s.query(e.embed_query("alpha"), 5, []) == []
    assert s.ids_for_document("d1") == ["a", "c"] and s.count() == 3
    s.upsert(["a"], vecs[:1], [{"document_id": "d9"}])  # upsert replaces
    assert s.count() == 3 and s.ids_for_document("d9") == ["a"]
    s.delete(["a", "zzz"])
    s.delete_document("d1")
    assert s.all_ids() == ["b"]
    s.reset()
    assert s.count() == 0 and s.query(e.embed_query("x"), 3) == []


def test_chroma_store_is_lazy_and_reports_missing_library(tmp_path):
    from pkb.errors import VectorStoreError

    store = ChromaVectorStore(tmp_path / "chroma", "st:BAAI/bge-small-en-v1.5")
    assert store.collection_name.startswith("pkb_st_BAAI_bge_small_en_v1_5_") and len(store.collection_name) <= 63
    try:
        import chromadb  # noqa: F401
    except ImportError:
        with pytest.raises(VectorStoreError, match="not installed"):
            store.count()


class FakeChromaCollection:
    """Records the calls our wrapper makes, mimicking the small slice of the chromadb API it uses."""

    def __init__(self):
        self.rows: dict[str, tuple[list[float], dict]] = {}
        self.calls = []

    def upsert(self, ids, embeddings, metadatas):
        self.calls.append(("upsert", len(ids)))
        for i, e, m in zip(ids, embeddings, metadatas):
            self.rows[i] = (e, m)

    def delete(self, ids=None, where=None):
        self.calls.append(("delete", ids, where))
        for i in list(self.rows):
            if (ids and i in ids) or (where and self.rows[i][1].get("document_id") == where.get("document_id")):
                del self.rows[i]

    def count(self):
        return len(self.rows)

    def get(self, where=None, include=None):
        return {"ids": [i for i, (_, m) in self.rows.items() if not where or m.get("document_id") == where["document_id"]]}

    def query(self, query_embeddings, n_results, where=None):
        self.calls.append(("query", n_results, where))
        q = np.asarray(query_embeddings[0])
        items = [(i, e, m) for i, (e, m) in self.rows.items() if not where or m["document_id"] in where["document_id"]["$in"]]
        items.sort(key=lambda t: -float(np.dot(q, np.asarray(t[1]))))
        top = items[:n_results]
        return {"ids": [[i for i, _, _ in top]], "distances": [[1.0 - float(np.dot(q, np.asarray(e))) for _, e, _ in top]]}


def test_chroma_wrapper_uses_the_expected_api(tmp_path):
    store = ChromaVectorStore(tmp_path / "chroma", "hashing:256")
    store._col = FakeChromaCollection()
    e = HashingEmbedder()
    v = e.embed_documents(["alpha beta", "gamma delta"])
    store.upsert(["a", "b"], v, [{"document_id": "d1", "version": 1}, {"document_id": "d2", "version": 1}])
    hits = store.query(e.embed_query("alpha beta"), 5)
    assert hits[0][0] == "a" and hits[0][1] == pytest.approx(1.0, abs=1e-5)  # similarity = 1 - cosine distance
    assert [i for i, _ in store.query(e.embed_query("alpha"), 5, ["d2"])] == ["b"]
    assert ("query", 2, {"document_id": {"$in": ["d2"]}}) in store._col.calls
    assert store.query(e.embed_query("x"), 5, []) == []
    assert store.ids_for_document("d1") == ["a"] and store.all_ids() == ["a", "b"] and store.count() == 2
    store.delete_document("d1")
    assert store.all_ids() == ["b"]
    store.delete(["b"])
    assert store.query(e.embed_query("x"), 3) == []  # empty collection


# ---- embedders and rerankers ---------------------------------------------------------------------------------------------------
def test_hashing_embedder_is_deterministic_normalised_and_similarity_aware():
    e = HashingEmbedder(dim=128)
    a, b, c = e.embed_documents(["gradient descent learning rate", "the learning rate of gradient descent", "pasta olive oil garlic"])
    assert np.allclose(np.linalg.norm(a), 1.0, atol=1e-5)
    assert cosine(a, b) > cosine(a, c)
    assert np.array_equal(e.embed_query("x y z"), HashingEmbedder(dim=128).embed_query("x y z"))
    assert e.embed_documents([]).shape == (0, 128)
    assert np.all(e.embed_query("") == 0)  # empty text: zero vector, no crash


def test_lexical_reranker_prefers_overlap():
    r = LexicalReranker()
    s = r.score("learning rate default", ["The default learning rate is 0.01.", "Pasta needs salted water."])
    assert s[0] > s[1] and r.score("q", []) == []


def test_sentence_transformer_backends_fail_politely_when_missing():
    from pkb.embeddings import SentenceTransformerEmbedder
    from pkb.errors import EmbeddingError
    from pkb.rerank import CrossEncoderReranker

    try:
        import sentence_transformers  # noqa: F401
        pytest.skip("sentence-transformers is installed: model loading is covered by the target-PC checklist")
    except ImportError:
        with pytest.raises(EmbeddingError, match="not installed"):
            SentenceTransformerEmbedder("any/model").embed_query("x")
        with pytest.raises(EmbeddingError, match="not installed"):
            CrossEncoderReranker("any/model").score("q", ["p"])


# ---- file names and an unconvinced reranker ----------------------------------------------------------------------------------------
def test_a_question_that_names_a_document_retrieves_that_document(make_services):
    svc = make_services()
    ingest_text(svc, "class 12th marksheet.txt", "Roll number 1234. Physics 85 Chemistry 90 Mathematics 95. Result: pass with distinction.")
    for i in range(6):  # lots of unrelated text that matches the question's other words better
        ingest_text(svc, f"notes {i}.txt", f"Notes {i}: how much did the team score in the match about topic {i}? Score {i} points in class.")
    res = svc.retriever.retrieve("how much did i score in class 12", mode="hybrid", final_k=4)
    assert "class 12th marksheet.txt" in {p.document_name for p in res.passages}
    assert [svc.db.get_document(d)["name"] for d in res.named_documents] == ["class 12th marksheet.txt"]


def test_two_documents_named_in_one_question_both_appear(make_services):
    svc = make_services()
    ingest_text(svc, "Alex 2024 Resume.txt", "Alex. Skills: Python and SQL. Education: BSc.")
    ingest_text(svc, "Alex 2026 Resume.txt", "Alex. Skills: Python, SQL and Rust. Education: BSc and MSc. Projects: compiler.")
    ingest_text(svc, "pasta.txt", COOKING)
    res = svc.retriever.retrieve("is my 2026 resume better than my 2024 resume", mode="hybrid", final_k=4)
    assert {"Alex 2024 Resume.txt", "Alex 2026 Resume.txt"} <= {p.document_name for p in res.passages}


def test_an_unrelated_single_word_does_not_count_as_naming_a_document(make_services):
    svc = make_services()
    ingest_text(svc, "Alex 2024 Resume.txt", "Alex. Skills: Python and SQL.")
    assert svc.retriever.retrieve("what is my best skill", mode="hybrid").named_documents == []


def test_dense_mode_ignores_file_names(make_services):
    svc = make_services()
    ingest_text(svc, "class 12th marksheet.txt", "Physics 85 Chemistry 90.")
    assert svc.retriever.retrieve("class 12", mode="dense").named_documents == []


def test_reranker_that_finds_nothing_does_not_scramble_the_hybrid_order(make_services):
    class Unconvinced:
        name = "unconvinced"

        def score(self, query, passages):  # noise-level probabilities, in reverse order of the passages
            return [0.001 * (len(passages) - i) / len(passages) for i in range(len(passages))]

    svc = make_services(reranker=Unconvinced())
    ingest_text(svc, "optimization.md", LEARNING)
    ingest_text(svc, "databases.md", DATABASES)
    plain = svc.retriever.retrieve("learning rate", mode="hybrid", rerank=False)
    res = svc.retriever.retrieve("learning rate", mode="hybrid", rerank=True)
    assert not res.reranked and res.rerank_skipped
    assert [p.chunk_id for p in res.passages] == [p.chunk_id for p in plain.passages]


def test_file_names_with_underscores_and_hyphens_are_split_into_words(make_services):
    svc = make_services()
    ingest_text(svc, "Alex_2024_Resume.txt", "Alex. Skills: Python and SQL.")
    ingest_text(svc, "my-2026-resume.txt", "Alex. Skills: Python, SQL and Rust.")
    res = svc.retriever.retrieve("compare my 2024 resume and 2026 resume", mode="hybrid")
    assert {svc.db.get_document(d)["name"] for d in res.named_documents} == {"Alex_2024_Resume.txt", "my-2026-resume.txt"}
