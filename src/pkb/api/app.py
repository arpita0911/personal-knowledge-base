"""FastAPI application factory. One process serves the JSON API under /api and, if present, the built React UI."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import APIRouter, FastAPI, File, Form, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from pkb import __version__
from pkb.api.schemas import CollectionIn, DocumentPatch, QueryIn
from pkb.config import ARMS
from pkb.errors import BadRequest, DuplicateDocument, NotFound, PkbError
from pkb.evaluation import runs
from pkb.services import Services

log = logging.getLogger(__name__)


def _doc_out(svc: Services, doc: dict[str, Any]) -> dict[str, Any]:
    out = dict(doc)
    out["stale"] = svc.ingestion.is_stale(doc)
    out["processing"] = doc["status"] in ("queued", "processing")
    out.pop("fingerprint", None)
    return out


def _read_upload(svc: Services, file: UploadFile) -> bytes:
    limit = svc.settings.max_upload_mb * 1024 * 1024
    data = file.file.read(limit + 1)
    return data


def build_router(svc: Services) -> APIRouter:
    r = APIRouter(prefix="/api")

    # ---- system ----------------------------------------------------------------------------------------------
    @r.get("/health")
    def health() -> dict[str, Any]:
        return {"status": "ok", "version": __version__, **svc.health()}

    @r.get("/settings")
    def settings() -> dict[str, Any]:
        return svc.public_settings()

    # ---- collections -----------------------------------------------------------------------------------------
    @r.get("/collections")
    def list_collections() -> list[dict[str, Any]]:
        return svc.db.list_collections()

    @r.post("/collections", status_code=201)
    def create_collection(body: CollectionIn) -> dict[str, Any]:
        return svc.db.create_collection(body.name)

    @r.delete("/collections/{collection_id}", status_code=204)
    def delete_collection(collection_id: str) -> None:
        svc.db.delete_collection(collection_id)

    # ---- documents ---------------------------------------------------------------------------------------------
    @r.get("/documents")
    def list_documents(q: str | None = None, collection_id: str | None = None, status: str | None = None) -> list[dict[str, Any]]:
        return [_doc_out(svc, d) for d in svc.db.list_documents(q=q, collection_id=collection_id, status=status)]

    @r.post("/documents", status_code=202)
    def upload_document(file: UploadFile = File(...), collection_id: str | None = Form(default=None), tags: str | None = Form(default=None),
                        doc_date: str | None = Form(default=None)) -> dict[str, Any]:
        tag_list = [t.strip() for t in (tags or "").split(",") if t.strip()]
        doc, ver = svc.ingestion.register_upload(file.filename or "upload", _read_upload(svc, file), collection_id=collection_id or None,
                                                 tags=tag_list, doc_date=doc_date or None)
        svc.manager.submit(doc["id"], ver["version"])
        return {"document": _doc_out(svc, svc.db.get_document(doc["id"])), "version": ver["version"]}

    @r.get("/documents/{document_id}")
    def get_document(document_id: str) -> dict[str, Any]:
        return _doc_out(svc, svc.db.get_document(document_id))

    @r.patch("/documents/{document_id}")
    def patch_document(document_id: str, body: DocumentPatch) -> dict[str, Any]:
        fields: dict[str, Any] = {}
        if body.name is not None:
            if not body.name.strip():
                raise BadRequest("The name cannot be empty.")
            fields["name"] = body.name.strip()
        if body.clear_collection:
            fields["collection_id"] = None
        elif body.collection_id is not None:
            fields["collection_id"] = body.collection_id
        if body.tags is not None:
            fields["tags"] = [t.strip() for t in body.tags if t.strip()]
        if body.doc_date is not None:
            fields["doc_date"] = body.doc_date.strip() or None
        return _doc_out(svc, svc.db.update_document(document_id, **fields))

    @r.put("/documents/{document_id}/file", status_code=202)
    def update_document_file(document_id: str, file: UploadFile = File(...)) -> dict[str, Any]:
        doc, ver = svc.ingestion.register_update(document_id, file.filename or "upload", _read_upload(svc, file))
        svc.manager.submit(document_id, ver["version"])
        return {"document": _doc_out(svc, doc), "version": ver["version"]}

    @r.post("/documents/{document_id}/reindex", status_code=202)
    def reindex_document(document_id: str) -> dict[str, Any]:
        doc, ver = svc.ingestion.register_reindex(document_id)
        svc.manager.submit(document_id, ver["version"])
        return {"document": _doc_out(svc, doc), "version": ver["version"]}

    @r.post("/documents/{document_id}/retry", status_code=202)
    def retry_document(document_id: str) -> dict[str, Any]:
        doc, ver = svc.ingestion.register_retry(document_id)
        svc.manager.submit(document_id, ver["version"])
        return {"document": _doc_out(svc, doc), "version": ver["version"]}

    @r.delete("/documents/{document_id}", status_code=204)
    def delete_document(document_id: str) -> None:
        svc.ingestion.delete_document(document_id)

    @r.get("/documents/{document_id}/versions")
    def document_versions(document_id: str) -> list[dict[str, Any]]:
        svc.db.get_document(document_id)
        return [{k: v for k, v in x.items() if k != "stored_path"} for x in svc.db.list_versions(document_id)]

    @r.get("/documents/{document_id}/chunks")
    def document_chunks(document_id: str) -> list[dict[str, Any]]:
        svc.db.get_document(document_id)
        return svc.db.list_passages(document_id)

    @r.get("/documents/{document_id}/file")
    def document_file(document_id: str) -> FileResponse:
        doc = svc.db.get_document(document_id)
        ver = svc.db.get_version(document_id, doc["active_version"] or doc["latest_version"])
        p = Path(ver["stored_path"] or "")
        if not p.is_file():
            raise NotFound("The stored file is no longer available.")
        return FileResponse(p, filename=ver["filename"])

    @r.post("/index/check")
    def check_index(repair: bool = False) -> dict[str, Any]:
        return svc.ingestion.check_index(repair=repair)

    # ---- question answering --------------------------------------------------------------------------------------
    @r.post("/query")
    def query(body: QueryIn) -> dict[str, Any]:
        arm = body.arm or svc.settings.arm
        if arm not in ARMS:
            raise BadRequest(f"Unknown arm {arm}.")
        return svc.qa.answer(body.question.strip(), arm, document_ids=body.document_ids, collection_ids=body.collection_ids, final_k=body.final_k)

    @r.get("/history")
    def history(limit: int = Query(default=50, ge=1, le=500)) -> list[dict[str, Any]]:
        return svc.db.list_queries(limit)

    @r.get("/history/{query_id}")
    def history_item(query_id: str) -> dict[str, Any]:
        return svc.db.get_query(query_id)

    @r.delete("/history/{query_id}", status_code=204)
    def history_delete(query_id: str) -> None:
        svc.db.delete_query(query_id)

    @r.delete("/history", status_code=204)
    def history_clear() -> None:
        svc.db.clear_queries()

    # ---- evaluation (read-only: runs are produced by `python -m pkb eval ...`) ------------------------------------------
    @r.get("/evaluation/runs")
    def evaluation_runs() -> list[dict[str, Any]]:
        return runs.list_runs(svc.settings.eval_runs_dir)

    @r.get("/evaluation/runs/{run_id}")
    def evaluation_run(run_id: str) -> dict[str, Any]:
        return runs.load_run(svc.settings.eval_runs_dir, run_id)

    @r.get("/evaluation/calibration")
    def evaluation_calibration() -> dict[str, Any]:
        th = svc.thresholds()
        return {"calibrated": th.calibrated, "thresholds": {k: getattr(th, k) for k in ("t_low", "t_high", "c_low", "c_high")}, "info": th.info}

    return r


def create_app(svc: Services) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        svc.close()

    app = FastAPI(title="Personal Knowledge Base", version=__version__, lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=list(svc.settings.cors_origins), allow_methods=["*"], allow_headers=["*"])

    @app.exception_handler(PkbError)
    async def pkb_error_handler(_req: Request, exc: PkbError) -> JSONResponse:
        body: dict[str, Any] = {"code": exc.code, "message": str(exc), "hint": exc.hint}
        if isinstance(exc, DuplicateDocument):
            body["existing_id"] = exc.existing_id
        return JSONResponse(status_code=exc.status, content={"error": body})

    @app.exception_handler(Exception)
    async def unexpected_error_handler(_req: Request, exc: Exception) -> JSONResponse:
        log.exception("unhandled error")
        return JSONResponse(status_code=500, content={"error": {"code": "internal", "message": "Something went wrong on the server.",
                                                                "hint": "See logs/pkb.log for details."}})

    app.include_router(build_router(svc))

    static = svc.settings.static_dir
    index = static / "index.html"
    if index.is_file():
        from fastapi.staticfiles import StaticFiles

        if (static / "assets").is_dir():
            app.mount("/assets", StaticFiles(directory=static / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str) -> FileResponse:
            if path.startswith("api/"):
                raise NotFound("Unknown API route.")
            candidate = (static / path).resolve()
            if path and static.resolve() in candidate.parents and candidate.is_file():
                return FileResponse(candidate)
            return FileResponse(index)

    return app
