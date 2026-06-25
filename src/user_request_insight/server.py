"""FastAPI backend for the user request insight workbench."""

from __future__ import annotations

import tempfile
from dataclasses import replace
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from user_request_insight.analyzer import analyze_clusters
from user_request_insight.clustering import cluster_questions
from user_request_insight.processor import ProcessingError, process_csv
from user_request_insight.storage import DEFAULT_STORE_DIR, InsightStore


STATIC_DIR = Path(__file__).parent / "static"
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
MAX_MULTIPART_OVERHEAD_BYTES = 1024 * 1024
MAX_REQUEST_BYTES = MAX_UPLOAD_BYTES + MAX_MULTIPART_OVERHEAD_BYTES
UPLOAD_CHUNK_BYTES = 1024 * 1024


def _upload_content_length_error(request: Request) -> tuple[int, str] | None:
    content_length = request.headers.get("content-length")
    if content_length is None:
        return 411, "Content-Length required"
    try:
        value = int(content_length)
    except ValueError:
        return 400, "Invalid Content-Length"
    if value < 0:
        return 400, "Invalid Content-Length"
    if value > MAX_REQUEST_BYTES:
        return 413, "Upload too large"
    return None


def _copy_upload_to_path(file: UploadFile, path: Path) -> None:
    copied_bytes = 0
    with path.open("wb") as handle:
        while chunk := file.file.read(UPLOAD_CHUNK_BYTES):
            copied_bytes += len(chunk)
            if copied_bytes > MAX_UPLOAD_BYTES:
                raise HTTPException(status_code=413, detail="Upload too large")
            handle.write(chunk)


def create_app(store: InsightStore | None = None) -> FastAPI:
    """Create the workbench API application."""
    insight_store = store or InsightStore(DEFAULT_STORE_DIR)
    api = FastAPI(title="User Request Insight Workbench")

    @api.middleware("http")
    async def reject_oversized_uploads(request: Request, call_next):
        if request.url.path == "/api/upload":
            upload_error = _upload_content_length_error(request)
            if upload_error is not None:
                status_code, detail = upload_error
                return JSONResponse({"detail": detail}, status_code=status_code)
        return await call_next(request)

    if STATIC_DIR.exists():
        api.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @api.get("/", response_class=HTMLResponse)
    def index():
        index_path = STATIC_DIR / "index.html"
        if index_path.exists():
            return FileResponse(index_path)
        return HTMLResponse(
            "<!doctype html><html><body><h1>User Request Insight Workbench</h1></body></html>"
        )

    @api.get("/api/batches")
    def list_batches():
        return insight_store.list_batches()

    @api.get("/api/datasets/{batch_id}")
    def get_dataset(batch_id: str):
        try:
            return insight_store.load_dataset(batch_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=f"Batch not found: {batch_id}") from exc

    @api.post("/api/upload")
    def upload_dataset(
        file: UploadFile = File(...),
        batch_id: str = Form(...),
        cluster_count: int = Form(12),
    ):
        tmp_path: Path | None = None
        try:
            if cluster_count < 1:
                raise HTTPException(
                    status_code=400, detail="cluster_count must be at least 1"
                )
            insight_store.batch_dir(batch_id)
            with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as handle:
                tmp_path = Path(handle.name)
            _copy_upload_to_path(file, tmp_path)

            processed = process_csv(tmp_path, batch_id=batch_id)
            clustered_requests, clusters = cluster_questions(
                processed.requests, cluster_count
            )
            processed = replace(processed, requests=clustered_requests)
            analyzed_clusters, opportunities = analyze_clusters(clusters)
            insight_store.save_dataset(processed, analyzed_clusters, opportunities)

            payload = processed.to_dict()
            payload["clusters"] = [
                cluster.to_dict() for cluster in analyzed_clusters
            ]
            payload["opportunities"] = [
                opportunity.to_dict() for opportunity in opportunities
            ]
            return payload
        except (ProcessingError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        finally:
            file.file.close()
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)

    return api


app = create_app()


def main() -> None:
    """Run the workbench API with uvicorn."""
    import uvicorn

    uvicorn.run("user_request_insight.server:app", host="127.0.0.1", port=8765)
