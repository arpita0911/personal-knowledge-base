"""Document lifecycle: upload, duplicate detection, update (versioned swap), failure handling, delete, retry, reindex, integrity."""

import pytest

from conftest import COOKING, DATABASES, LEARNING, ingest_text
from pkb.embeddings import HashingEmbedder
from pkb.errors import BadRequest, Busy, DuplicateDocument, FileTooLarge, UnsupportedFile


def chunk_ids(svc, doc_id):
    return svc.db.list_chunk_ids(doc_id)


def test_upload_indexes_chunks_in_every_store(make_services):
    svc = make_services()
    doc = ingest_text(svc, "notes.md", LEARNING)
    assert doc["status"] == "indexed" and doc["active_version"] == 1 and doc["chunk_count"] >= 2
    ids = chunk_ids(svc, doc["id"])
    assert svc.store.ids_for_document(doc["id"]) == sorted(ids)  # SQLite and the vector store agree
    assert svc.db.sparse_search("learning rate", 5, [doc["id"]])  # FTS row exists
    v = svc.db.get_version(doc["id"], 1)
    assert v["status"] == "indexed" and v["fingerprint"] == svc.ingestion.fingerprint and v["ingestion_seconds"] is not None


def test_chunks_keep_page_heading_and_stable_ids(make_services):
    svc = make_services()
    doc = ingest_text(svc, "notes.md", LEARNING)
    passages = svc.db.list_passages(doc["id"])
    assert [p["idx"] for p in passages] == list(range(len(passages)))
    assert passages[0]["chunk_id"] == f"{doc['id']}:v1:0000" and passages[0]["heading"] == "Learning rate" and passages[0]["page"] is None


def test_duplicate_upload_is_rejected_with_the_existing_id(make_services):
    svc = make_services()
    doc = ingest_text(svc, "notes.md", LEARNING)
    with pytest.raises(DuplicateDocument) as exc:
        svc.ingestion.register_upload("copy-of-notes.md", LEARNING.encode())
    assert exc.value.existing_id == doc["id"] and svc.db.stats()["documents"] == 1


def test_upload_validation(make_services):
    svc = make_services()
    with pytest.raises(UnsupportedFile):
        svc.ingestion.register_upload("picture.png", b"abc")
    with pytest.raises(BadRequest):
        svc.ingestion.register_upload("empty.txt", b"")
    svc.ingestion.max_upload_bytes = 10
    with pytest.raises(FileTooLarge):
        svc.ingestion.register_upload("big.txt", b"x" * 11)
    assert svc.db.stats()["documents"] == 0  # nothing half-registered


def test_update_swaps_versions_and_leaves_no_obsolete_content(make_services):
    svc = make_services()
    doc = ingest_text(svc, "notes.md", LEARNING)
    old_ids = chunk_ids(svc, doc["id"])
    new_text = LEARNING.replace("0.01", "0.05") + "\n## Schedules\nA cosine schedule decays the learning rate smoothly.\n"
    _, ver = svc.ingestion.register_update(doc["id"], "notes.md", new_text.encode())
    assert svc.db.get_document(doc["id"])["status"] == "queued" and svc.db.get_document(doc["id"])["active_version"] == 1  # old stays active
    assert svc.ingestion.process(doc["id"], ver["version"])
    cur = svc.db.get_document(doc["id"])
    assert cur["active_version"] == 2 and cur["status"] == "indexed"
    new_ids = chunk_ids(svc, doc["id"])
    assert set(new_ids).isdisjoint(old_ids) and all(":v2:" in i for i in new_ids)
    assert svc.store.ids_for_document(doc["id"]) == sorted(new_ids)  # old vectors are gone
    assert not [p for p in svc.db.sparse_search("0.01", 10) if p[0] in old_ids]  # old FTS rows are gone
    assert svc.db.get_version(doc["id"], 1)["status"] == "superseded" and svc.db.get_version(doc["id"], 1)["chunk_count"] == 0
    assert svc.ingestion.check_index()["ok"]


def test_failed_update_keeps_the_old_version_searchable(make_services, monkeypatch):
    svc = make_services()
    doc = ingest_text(svc, "notes.md", LEARNING)
    before = chunk_ids(svc, doc["id"])
    _, ver = svc.ingestion.register_update(doc["id"], "notes.md", (LEARNING + "\nExtra sentence about weight decay in training.\n").encode())

    def boom(texts):
        raise RuntimeError("embedder exploded")

    monkeypatch.setattr(svc.embedder, "embed_documents", boom)
    assert svc.ingestion.process(doc["id"], ver["version"]) is False
    cur = svc.db.get_document(doc["id"])
    assert cur["status"] == "indexed" and cur["active_version"] == 1 and "Update to version 2 failed" in cur["last_error"]
    assert chunk_ids(svc, doc["id"]) == before and svc.store.ids_for_document(doc["id"]) == sorted(before)
    assert svc.db.get_version(doc["id"], 2)["status"] == "failed"
    assert svc.db.sparse_search("learning rate", 3)  # still searchable
    assert svc.ingestion.check_index()["ok"]


def test_failure_after_vectors_written_rolls_the_vectors_back(make_services, monkeypatch):
    svc = make_services()
    doc, ver = svc.ingestion.register_upload("notes.md", LEARNING.encode())
    real = svc.db.insert_chunks

    def boom(rows, conn=None):
        raise RuntimeError("disk full")

    monkeypatch.setattr(svc.db, "insert_chunks", boom)
    assert svc.ingestion.process(doc["id"], ver["version"]) is False
    assert svc.store.count() == 0 and svc.db.stats()["chunks"] == 0  # no orphan vectors, no partial chunks
    d = svc.db.get_document(doc["id"])
    assert d["status"] == "failed" and "disk full" in d["last_error"] and d["active_version"] is None
    monkeypatch.setattr(svc.db, "insert_chunks", real)
    doc2, ver2 = svc.ingestion.register_retry(doc["id"])  # the same version can be retried
    assert svc.ingestion.process(doc["id"], ver2["version"]) and svc.db.get_document(doc["id"])["status"] == "indexed"


def test_unreadable_files_fail_cleanly(make_services):
    svc = make_services()
    doc, ver = svc.ingestion.register_upload("broken.pdf", b"%PDF-1.4 this is not really a pdf")
    assert svc.ingestion.process(doc["id"], ver["version"]) is False
    d = svc.db.get_document(doc["id"])
    assert d["status"] == "failed" and d["last_error"] and svc.db.stats()["chunks"] == 0 and svc.store.count() == 0
    doc2, ver2 = svc.ingestion.register_upload("tiny.txt", b"hi")
    assert svc.ingestion.process(doc2["id"], ver2["version"]) is False
    assert "extractable text" in svc.db.get_document(doc2["id"])["last_error"]


def test_delete_removes_chunks_vectors_fts_and_files(make_services):
    svc = make_services()
    a = ingest_text(svc, "a.md", LEARNING)
    ingest_text(svc, "b.md", DATABASES)
    path = svc.db.get_version(a["id"], 1)["stored_path"]
    svc.ingestion.delete_document(a["id"])
    assert svc.db.stats()["documents"] == 1 and not svc.store.ids_for_document(a["id"])
    assert not svc.db.sparse_search("learning rate gradient", 10)  # FTS no longer finds the deleted document
    assert not svc.db.list_chunk_ids(a["id"]) and not __import__("pathlib").Path(path).exists()
    assert svc.db.sparse_search("transaction atomic", 5)  # the other document is untouched
    assert svc.ingestion.check_index()["ok"] and svc.db.fts_integrity()


def test_delete_while_processing_is_refused(make_services):
    svc = make_services()
    doc, ver = svc.ingestion.register_upload("a.md", LEARNING.encode())
    lock = svc.ingestion._lock(doc["id"])
    lock.acquire()
    try:
        with pytest.raises(Busy):
            svc.ingestion.delete_document(doc["id"])
    finally:
        lock.release()


def test_update_while_queued_is_refused(make_services):
    svc = make_services()
    doc, _ = svc.ingestion.register_upload("a.md", LEARNING.encode())
    with pytest.raises(Busy):
        svc.ingestion.register_update(doc["id"], "a.md", b"something else entirely, long enough to be text")


def test_update_with_identical_bytes_is_a_duplicate(make_services):
    svc = make_services()
    doc = ingest_text(svc, "a.md", LEARNING)
    with pytest.raises(DuplicateDocument, match="identical"):
        svc.ingestion.register_update(doc["id"], "a.md", LEARNING.encode())


def test_config_change_marks_documents_stale_and_reindex_fixes_it(make_services):
    svc = make_services()
    doc = ingest_text(svc, "a.md", LEARNING)
    assert not svc.ingestion.is_stale(svc.db.get_document(doc["id"]))
    svc.ingestion.params = type(svc.ingestion.params)(chunk_chars=400, overlap_chars=50, min_chunk_chars=60)  # new chunking config
    assert svc.ingestion.is_stale(svc.db.get_document(doc["id"]))
    _, ver = svc.ingestion.register_reindex(doc["id"])
    assert svc.ingestion.process(doc["id"], ver["version"])
    cur = svc.db.get_document(doc["id"])
    assert not svc.ingestion.is_stale(cur) and cur["active_version"] == ver["version"]
    assert svc.ingestion.check_index()["ok"]


def test_embedding_model_change_changes_the_fingerprint(make_services):
    svc = make_services()
    before = svc.ingestion.fingerprint
    svc.embedder = HashingEmbedder(dim=128)
    svc.ingestion.embedder = svc.embedder
    assert svc.ingestion.fingerprint != before


def test_restart_recovery_marks_interrupted_jobs_failed_and_requeues_queued_ones(make_services):
    svc = make_services()
    a, va = svc.ingestion.register_upload("a.md", LEARNING.encode())
    b, vb = svc.ingestion.register_upload("b.md", DATABASES.encode())
    svc.db.update_version(a["id"], va["version"], status="processing")  # simulate a crash mid-ingestion
    svc.db.update_document(a["id"], status="processing")
    requeue = svc.ingestion.recover_interrupted()
    assert requeue == [(b["id"], vb["version"])]
    assert svc.db.get_document(a["id"])["status"] == "failed" and "restart" in svc.db.get_document(a["id"])["last_error"]
    svc.ingestion.register_retry(a["id"])
    assert svc.ingestion.process(a["id"], va["version"])


def test_check_index_detects_and_repairs_orphans(make_services):
    svc = make_services()
    doc = ingest_text(svc, "a.md", LEARNING)
    import numpy as np

    svc.store.upsert(["ghost:v1:0000"], np.ones((1, 256), dtype=np.float32), [{"document_id": "ghost", "version": 1}])  # orphan vector
    victim = chunk_ids(svc, doc["id"])[0]
    svc.store.delete([victim])  # a chunk whose vector is missing
    report = svc.ingestion.check_index()
    assert not report["ok"] and report["orphan_vectors"] == 1 and report["missing_vectors"] == 1 and report["documents_needing_reindex"] == [doc["id"]]
    fixed = svc.ingestion.check_index(repair=True)
    assert fixed["repaired"] and "ghost:v1:0000" not in svc.store.all_ids()
    assert svc.ingestion.check_index()["orphan_vectors"] == 0


def test_stale_vectors_never_surface_in_retrieval(make_services):
    """Even if a vector of an old version is left behind, hydration from SQLite hides it."""
    svc = make_services()
    doc = ingest_text(svc, "a.md", LEARNING)
    old_ids = chunk_ids(svc, doc["id"])
    old_vecs = svc.embedder.embed_documents(["learning rate step size"] * len(old_ids))
    _, ver = svc.ingestion.register_update(doc["id"], "a.md", (LEARNING + "\nAnother sentence about regularisation and weights in training.\n").encode())
    svc.ingestion.process(doc["id"], ver["version"])
    svc.store.upsert(old_ids, old_vecs, [{"document_id": doc["id"], "version": 1}] * len(old_ids))  # resurrect obsolete vectors
    res = svc.retriever.retrieve("learning rate step size", mode="dense")
    assert res.dropped_obsolete >= 1 and all(":v2:" in p.chunk_id for p in res.passages)


def test_many_documents_stay_isolated(make_services):
    svc = make_services()
    a, b, c = ingest_text(svc, "a.md", LEARNING), ingest_text(svc, "b.md", DATABASES), ingest_text(svc, "c.md", COOKING)
    svc.ingestion.delete_document(b["id"])
    assert {d["id"] for d in svc.db.list_documents()} == {a["id"], c["id"]}
    assert {i.split(":")[0] for i in svc.store.all_ids()} == {a["id"], c["id"]}
