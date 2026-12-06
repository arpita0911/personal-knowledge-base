"""HTTP API through FastAPI's TestClient with in-process fakes (no server, model or network)."""


import pytest
from fastapi.testclient import TestClient

from conftest import DATABASES, LEARNING, answer
from pkb.api.app import create_app
from pkb.config import load_settings
from pkb.evaluation import runs


@pytest.fixture
def api(make_services):
    def _build(*responses):
        svc = make_services(*responses)
        client = TestClient(create_app(svc), raise_server_exceptions=False)
        return svc, client
    return _build


def upload(client, name, text, **form):
    return client.post("/api/documents", files={"file": (name, text.encode("utf-8"), "text/plain")}, data=form)


def upload_and_wait(svc, client, name, text, **form):
    r = upload(client, name, text, **form)
    assert r.status_code == 202, r.text
    svc.manager.wait_idle(timeout=20)
    return client.get(f"/api/documents/{r.json()['document']['id']}").json()


# ---- system ---------------------------------------------------------------------------------------------------------------
def test_health_and_settings(api):
    svc, c = api()
    h = c.get("/api/health").json()
    assert h["status"] == "ok" and h["ollama"]["reachable"] and h["library"]["documents"] == 0 and h["calibration"]["calibrated"] is False
    s = c.get("/api/settings").json()
    assert s["llm_model"] == "qwen3:8b" and set(s["arms"]) == {"A0", "A1", "A2", "A3"} and s["fingerprint"] == svc.ingestion.fingerprint


# ---- collections -----------------------------------------------------------------------------------------------------------
def test_collections_crud(api):
    _, c = api()
    col = c.post("/api/collections", json={"name": "Course notes"})
    assert col.status_code == 201 and col.json()["name"] == "Course notes"
    assert c.post("/api/collections", json={"name": "course notes"}).status_code == 400  # case-insensitive duplicate
    assert c.post("/api/collections", json={"name": ""}).status_code == 422
    assert [x["name"] for x in c.get("/api/collections").json()] == ["Course notes"]
    assert c.delete(f"/api/collections/{col.json()['id']}").status_code == 204
    assert c.delete("/api/collections/col_missing").status_code == 404


# ---- documents -------------------------------------------------------------------------------------------------------------
def test_upload_process_list_and_inspect(api):
    svc, c = api()
    col = c.post("/api/collections", json={"name": "ml"}).json()
    r = upload(c, "notes.md", LEARNING, collection_id=col["id"], tags="ml, optimisation", doc_date="2025-02-10")
    assert r.status_code == 202 and r.json()["document"]["status"] in ("queued", "processing", "indexed") and r.json()["version"] == 1
    doc_id = r.json()["document"]["id"]
    svc.manager.wait_idle(timeout=20)
    d = c.get(f"/api/documents/{doc_id}").json()
    assert d["status"] == "indexed" and d["chunk_count"] >= 2 and d["tags"] == ["ml", "optimisation"] and d["collection_name"] == "ml"
    assert d["doc_date"] == "2025-02-10" and d["stale"] is False and d["processing"] is False and "fingerprint" not in d
    assert [x["id"] for x in c.get("/api/documents", params={"q": "notes"}).json()] == [doc_id]
    assert c.get("/api/documents", params={"q": "zzz"}).json() == []
    assert [x["id"] for x in c.get("/api/documents", params={"collection_id": col["id"], "status": "indexed"}).json()] == [doc_id]
    chunks = c.get(f"/api/documents/{doc_id}/chunks").json()
    assert chunks[0]["heading"] == "Learning rate" and chunks[0]["chunk_id"].startswith(doc_id)
    versions = c.get(f"/api/documents/{doc_id}/versions").json()
    assert versions[0]["status"] == "indexed" and "stored_path" not in versions[0]
    assert c.get(f"/api/documents/{doc_id}/file").content.startswith(b"# Optimization notes")


def test_upload_errors_are_clear(api):
    svc, c = api()
    assert upload(c, "photo.png", "x").status_code == 415
    assert upload(c, "empty.txt", "").status_code == 400
    svc.ingestion.max_upload_bytes = 5
    r = upload(c, "big.txt", "123456")
    assert r.status_code == 413 and r.json()["error"]["code"] == "file_too_large"
    svc.ingestion.max_upload_bytes = 10**7
    first = upload_and_wait(svc, c, "a.md", LEARNING)
    dup = upload(c, "same-content.md", LEARNING)
    assert dup.status_code == 409 and dup.json()["error"]["code"] == "duplicate_document" and dup.json()["error"]["existing_id"] == first["id"]
    assert c.get("/api/documents/doc_missing").status_code == 404 and c.get("/api/documents/doc_missing").json()["error"]["code"] == "not_found"


def test_failed_ingestion_is_visible_and_retryable(api):
    svc, c = api()
    r = upload(c, "broken.pdf", "this is not a pdf at all")
    svc.manager.wait_idle(timeout=20)
    d = c.get(f"/api/documents/{r.json()['document']['id']}").json()
    assert d["status"] == "failed" and d["last_error"] and d["active_version"] is None
    assert c.get("/api/documents", params={"status": "failed"}).json()[0]["id"] == d["id"]
    assert c.post(f"/api/documents/{d['id']}/retry").status_code == 202  # retry runs again (and fails again, with the same reason)
    svc.manager.wait_idle(timeout=20)
    assert c.get(f"/api/documents/{d['id']}").json()["status"] == "failed"
    assert c.post("/api/documents/doc_missing/retry").status_code == 404


def test_update_delete_and_reindex(api):
    svc, c = api()
    d = upload_and_wait(svc, c, "notes.md", LEARNING)
    new = LEARNING + "\n## Schedules\nA cosine schedule decays the learning rate smoothly over training.\n"
    r = c.put(f"/api/documents/{d['id']}/file", files={"file": ("notes.md", new.encode(), "text/plain")})
    assert r.status_code == 202 and r.json()["version"] == 2
    svc.manager.wait_idle(timeout=20)
    d2 = c.get(f"/api/documents/{d['id']}").json()
    assert d2["active_version"] == 2 and d2["chunk_count"] > d["chunk_count"]
    assert c.put(f"/api/documents/{d['id']}/file", files={"file": ("notes.md", new.encode(), "text/plain")}).status_code == 409  # identical
    assert c.post(f"/api/documents/{d['id']}/reindex").status_code == 202
    svc.manager.wait_idle(timeout=20)
    assert c.get(f"/api/documents/{d['id']}").json()["active_version"] == 3
    assert c.post("/api/index/check").json()["ok"] is True
    assert c.delete(f"/api/documents/{d['id']}").status_code == 204
    assert c.get(f"/api/documents/{d['id']}").status_code == 404 and c.get("/api/documents").json() == []
    assert svc.store.count() == 0 and svc.db.stats()["chunks"] == 0
    assert c.delete(f"/api/documents/{d['id']}").status_code == 404


def test_patch_metadata_without_reindexing(api):
    svc, c = api()
    d = upload_and_wait(svc, c, "notes.md", LEARNING)
    col = c.post("/api/collections", json={"name": "ml"}).json()
    p = c.patch(f"/api/documents/{d['id']}", json={"name": "Optimization", "collection_id": col["id"], "tags": [" a ", "", "b"], "doc_date": "2025-01-01"}).json()
    assert (p["name"], p["collection_name"], p["tags"], p["doc_date"]) == ("Optimization", "ml", ["a", "b"], "2025-01-01") and p["active_version"] == 1
    assert c.patch(f"/api/documents/{d['id']}", json={"clear_collection": True}).json()["collection_id"] is None
    assert c.patch(f"/api/documents/{d['id']}", json={"collection_id": "col_missing"}).status_code == 404
    assert c.patch(f"/api/documents/{d['id']}", json={"name": ""}).status_code == 422


def test_renaming_changes_citations_immediately(api):
    svc, c = api()
    d = upload_and_wait(svc, c, "notes.md", LEARNING)
    c.patch(f"/api/documents/{d['id']}", json={"name": "Renamed notes"})
    n = next(i for i, p in enumerate(svc.retriever.retrieve("default learning rate", mode="hybrid", rerank=True).passages, 1) if "0.01" in p.text)
    svc.llm.queue.append(answer(f"The default learning rate is 0.01 [S{n}]."))
    r = c.post("/api/query", json={"question": "What is the default learning rate?"}).json()
    assert r["citations"][0]["document_name"] == "Renamed notes"  # names come from stored metadata, never from the model


# ---- query / history ----------------------------------------------------------------------------------------------------------
def test_query_roundtrip_history_and_scopes(api):
    svc, c = api()
    a = upload_and_wait(svc, c, "optimization.md", LEARNING)
    b = upload_and_wait(svc, c, "databases.md", DATABASES)
    n = next(i for i, p in enumerate(svc.retriever.retrieve("default learning rate", mode="hybrid", rerank=True).passages, 1) if "0.01" in p.text)
    svc.llm.queue.append(answer(f"The default learning rate is 0.01 [S{n}]."))
    res = c.post("/api/query", json={"question": " What is the default learning rate? "})
    body = res.json()
    assert res.status_code == 200 and body["status"] == "answered" and body["arm"] == "A3" and body["citations"][0]["document_id"] == a["id"]
    assert body["citations"][0]["excerpt"] and body["timings_ms"]["total"] > 0 and body["models"]["llm"] == "qwen3:8b" and body["id"]
    hist = c.get("/api/history").json()
    assert hist[0]["question"] == "What is the default learning rate?" and hist[0]["status"] == "answered"
    full = c.get(f"/api/history/{body['id']}").json()
    assert full["response"]["answer"] == body["answer"] and full["response"]["citations"]
    svc.llm.queue.append(answer("Atomicity means all or nothing [S1]."))
    scoped = c.post("/api/query", json={"question": "What is atomicity?", "arm": "A1", "document_ids": [b["id"]]})
    assert scoped.status_code == 200 and scoped.json()["arm"] == "A1" and {p["document_id"] for p in scoped.json()["retrieved"]} == {b["id"]}
    assert c.delete(f"/api/history/{body['id']}").status_code == 204 and c.get(f"/api/history/{body['id']}").status_code == 404
    assert c.delete("/api/history").status_code == 204 and c.get("/api/history").json() == []


def test_query_validation_and_errors(api):
    _, c = api()
    assert c.post("/api/query", json={"question": ""}).status_code == 422
    assert c.post("/api/query", json={"question": "x", "arm": "A9"}).status_code == 422
    assert c.post("/api/query", json={"question": "x" * 2001}).status_code == 422
    empty = c.post("/api/query", json={"question": "anything"}).json()
    assert empty["status"] == "insufficient" and "no indexed documents" in empty["answer"]


def test_llm_outage_is_reported_in_the_body_with_evidence(api):
    from pkb.errors import LLMUnavailable

    svc, c = api(LLMUnavailable("Cannot reach Ollama"))
    upload_and_wait(svc, c, "optimization.md", LEARNING)
    body = c.post("/api/query", json={"question": "What is the default learning rate?", "arm": "A1"}).json()
    assert body["status"] == "error" and body["error"]["code"] == "llm_unavailable" and body["retrieved"]


def test_unexpected_errors_become_clean_500s(api, monkeypatch):
    svc, c = api()
    monkeypatch.setattr(svc.db, "list_collections", lambda: (_ for _ in ()).throw(RuntimeError("boom")))
    r = c.get("/api/collections")
    assert r.status_code == 500 and r.json()["error"]["code"] == "internal" and "boom" not in r.text  # internals are not leaked


# ---- evaluation ------------------------------------------------------------------------------------------------------------------
def test_evaluation_endpoints_serve_run_summaries(api):
    svc, c = api()
    assert c.get("/api/evaluation/runs").json() == []
    runs.write_summary(svc.settings.eval_runs_dir, {"run_id": "exp-1", "created_utc": "2026-12-01T10:00:00+00:00", "split": "test", "n_questions": 57, "repeats": 1,
                                                    "config": {"llm": {"model": "qwen3:8b"}}, "arms": {"A0": {"metrics": {}}, "A3": {"metrics": {}}}})
    listed = c.get("/api/evaluation/runs").json()
    assert listed[0]["run_id"] == "exp-1" and listed[0]["arms"] == ["A0", "A3"] and listed[0]["llm"] == "qwen3:8b"
    assert c.get("/api/evaluation/runs/exp-1").json()["n_questions"] == 57
    assert c.get("/api/evaluation/runs/nope").status_code == 404
    assert c.get("/api/evaluation/runs/..%2Fsecret").status_code in (404, 422)
    cal = c.get("/api/evaluation/calibration").json()
    assert cal["calibrated"] is False and set(cal["thresholds"]) == {"t_low", "t_high", "c_low", "c_high"}


# ---- static UI ------------------------------------------------------------------------------------------------------------------------
def test_built_frontend_is_served_with_spa_fallback(make_services, tmp_path):
    static = tmp_path / "dist"
    (static / "assets").mkdir(parents=True)
    (static / "index.html").write_text("<html>app</html>", encoding="utf-8")
    (static / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("top secret", encoding="utf-8")
    base = load_settings(env={"PKB_DATA_DIR": str(tmp_path / "data"), "PKB_STATIC_DIR": str(static), "PKB_EMBEDDING_BACKEND": "hashing",
                              "PKB_VECTOR_BACKEND": "memory", "PKB_RERANKER_BACKEND": "none"}, use_dotenv=False, toml_path=tmp_path / "x.toml")
    from pkb.db import Database
    from pkb.embeddings import HashingEmbedder
    from pkb.services import build_services
    from pkb.vectorstore import InMemoryVectorStore
    from conftest import FakeLLM

    svc = build_services(base, llm=FakeLLM(), embedder=HashingEmbedder(), store=InMemoryVectorStore(), reranker=None, db=Database(":memory:"), start_worker=False)
    c = TestClient(create_app(svc))
    assert c.get("/").text == "<html>app</html>" and c.get("/library").text == "<html>app</html>"  # client-side routes fall back to index.html
    assert c.get("/assets/app.js").text == "console.log(1)"
    assert c.get("/api/nope").status_code == 404 and c.get("/api/nope").json()["error"]["code"] == "not_found"
    assert "top secret" not in c.get("/..%2Fsecret.txt").text and "top secret" not in c.get("/%2e%2e/secret.txt").text
    svc.close()
