from __future__ import annotations

import csv
import io
import json

import anyio
import pytest
import starlette.formparsers
from fastapi.testclient import TestClient

from user_request_insight import server as server_module
from user_request_insight.server import create_app
from user_request_insight.storage import InsightStore


REQUIRED_ROW = {
    "dt": "2026-06-01",
    "dteventtime": "2026-06-01 10:00:00",
    "uid": "u1",
    "vopenid": "v1",
    "competency_tag_v2": "wow",
    "locallang": "zh",
    "sceneid": "scene",
    "chatsubscene": "chat",
    "intent": r'["intent", "qa"]',
    "content": "如何用可视化编程分发装备？",
}


def _write_csv(path, rows: list[dict[str, str]], fieldnames=None) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames or list(REQUIRED_ROW))
        writer.writeheader()
        writer.writerows(rows)


def _client(tmp_path) -> TestClient:
    app = create_app(InsightStore(tmp_path / "store"))
    return TestClient(app)


def _csv_bytes(tmp_path, rows: list[dict[str, str]]) -> bytes:
    csv_path = tmp_path / "requests.csv"
    _write_csv(csv_path, rows)
    return csv_path.read_bytes()


def _post_upload_asgi(
    tmp_path, headers: list[tuple[bytes, bytes]]
) -> tuple[int, dict[str, str]]:
    app = create_app(InsightStore(tmp_path / "store"))
    messages = []
    body = b"--x\r\n"

    async def receive():
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(message):
        messages.append(message)

    async def run_app():
        await app(
            {
                "type": "http",
                "asgi": {"version": "3.0"},
                "http_version": "1.1",
                "method": "POST",
                "scheme": "http",
                "path": "/api/upload",
                "raw_path": b"/api/upload",
                "query_string": b"",
                "headers": headers,
                "client": ("testclient", 50000),
                "server": ("testserver", 80),
            },
            receive,
            send,
        )

    anyio.run(run_app)
    status = next(
        message["status"]
        for message in messages
        if message["type"] == "http.response.start"
    )
    response_body = b"".join(
        message.get("body", b"")
        for message in messages
        if message["type"] == "http.response.body"
    )
    return status, json.loads(response_body.decode("utf-8"))


def test_upload_and_fetch_dataset(tmp_path) -> None:
    csv_path = tmp_path / "requests.csv"
    _write_csv(csv_path, [REQUIRED_ROW])
    client = _client(tmp_path)

    with csv_path.open("rb") as handle:
        response = client.post(
            "/api/upload",
            data={"batch_id": "week-1", "cluster_count": "12"},
            files={"file": ("requests.csv", handle, "text/csv")},
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["batch"]["batch_id"] == "week-1"
    assert payload["batch"]["real_rows"] == 1
    assert payload["clusters"]
    assert payload["opportunities"]
    assert payload["opportunities"][0]["cluster_id"] == payload["clusters"][0]["cluster_id"]
    assert payload["opportunities"][0]["cluster_name"] == payload["clusters"][0]["name"]

    batches = client.get("/api/batches")
    assert batches.status_code == 200
    assert [batch["batch_id"] for batch in batches.json()] == ["week-1"]

    saved = client.get("/api/datasets/week-1")
    assert saved.status_code == 200
    assert saved.json()["batch"]["batch_id"] == "week-1"
    assert saved.json()["requests"][0]["content"] == "如何用可视化编程分发装备？"
    assert saved.json()["opportunities"][0]["cluster_id"] == saved.json()["clusters"][0]["cluster_id"]
    assert saved.json()["opportunities"][0]["cluster_name"] == saved.json()["clusters"][0]["name"]


def test_missing_batch_returns_404(tmp_path) -> None:
    response = _client(tmp_path).get("/api/datasets/week-missing")

    assert response.status_code == 404


def test_bad_csv_missing_columns_returns_400(tmp_path) -> None:
    csv_path = tmp_path / "bad.csv"
    _write_csv(csv_path, [{"content": "如何用可视化编程分发装备？"}], fieldnames=["content"])
    client = _client(tmp_path)

    with csv_path.open("rb") as handle:
        response = client.post(
            "/api/upload",
            data={"batch_id": "week-1"},
            files={"file": ("bad.csv", handle, "text/csv")},
        )

    assert response.status_code == 400
    assert "Missing required columns" in response.json()["detail"]


def test_invalid_batch_id_upload_returns_400_without_writing_outside_store(tmp_path) -> None:
    csv_path = tmp_path / "requests.csv"
    _write_csv(csv_path, [REQUIRED_ROW])
    client = _client(tmp_path)

    with csv_path.open("rb") as handle:
        response = client.post(
            "/api/upload",
            data={"batch_id": "../escape"},
            files={"file": ("requests.csv", handle, "text/csv")},
        )

    assert response.status_code == 400
    assert "Invalid batch_id" in response.json()["detail"]
    assert not (tmp_path / "escape").exists()
    assert not (tmp_path / "store" / "batches" / "escape").exists()


def test_upload_rejects_windows_reserved_batch_id_with_400(tmp_path) -> None:
    csv_path = tmp_path / "requests.csv"
    _write_csv(csv_path, [REQUIRED_ROW])
    client = _client(tmp_path)

    with csv_path.open("rb") as handle:
        response = client.post(
            "/api/upload",
            data={"batch_id": "NUL"},
            files={"file": ("requests.csv", handle, "text/csv")},
        )

    assert response.status_code == 400
    assert "Invalid batch_id" in response.json()["detail"]


def test_upload_rejects_cluster_count_below_one_without_creating_dataset(tmp_path) -> None:
    csv_path = tmp_path / "requests.csv"
    _write_csv(csv_path, [REQUIRED_ROW])
    client = _client(tmp_path)

    with csv_path.open("rb") as handle:
        response = client.post(
            "/api/upload",
            data={"batch_id": "week-zero", "cluster_count": "0"},
            files={"file": ("requests.csv", handle, "text/csv")},
        )

    assert response.status_code == 400
    assert response.json()["detail"] == "cluster_count must be at least 1"
    assert client.get("/api/datasets/week-zero").status_code == 404


def test_upload_rejects_files_over_max_upload_size(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(server_module, "MAX_UPLOAD_BYTES", 8)
    client = _client(tmp_path)

    response = client.post(
        "/api/upload",
        data={"batch_id": "week-large"},
        files={"file": ("large.csv", b"012345678", "text/csv")},
    )

    assert response.status_code == 413
    assert response.json()["detail"] == "Upload too large"
    assert client.get("/api/datasets/week-large").status_code == 404


def test_upload_rejects_oversized_content_length_before_multipart_spooling(
    tmp_path, monkeypatch
) -> None:
    monkeypatch.setattr(server_module, "MAX_REQUEST_BYTES", 1)

    def fail_if_multipart_spools_file(*args, **kwargs):
        raise AssertionError("multipart parser should not spool file")

    monkeypatch.setattr(
        starlette.formparsers,
        "SpooledTemporaryFile",
        fail_if_multipart_spools_file,
    )
    client = _client(tmp_path)

    response = client.post(
        "/api/upload",
        data={"batch_id": "week-content-length"},
        files={"file": ("requests.csv", b"x", "text/csv")},
    )

    assert response.status_code == 413
    assert response.json()["detail"] == "Upload too large"
    assert client.get("/api/datasets/week-content-length").status_code == 404


def test_upload_requires_content_length_before_multipart_spooling(
    tmp_path, monkeypatch
) -> None:
    def fail_if_multipart_spools_file(*args, **kwargs):
        raise AssertionError("multipart parser should not spool file")

    monkeypatch.setattr(
        starlette.formparsers,
        "SpooledTemporaryFile",
        fail_if_multipart_spools_file,
    )

    status, payload = _post_upload_asgi(
        tmp_path,
        headers=[(b"content-type", b"multipart/form-data; boundary=x")],
    )

    assert status == 411
    assert payload["detail"] == "Content-Length required"


@pytest.mark.parametrize("content_length", [b"not-an-int", b"-1"])
def test_upload_rejects_invalid_content_length_before_multipart_spooling(
    tmp_path, monkeypatch, content_length: bytes
) -> None:
    def fail_if_multipart_spools_file(*args, **kwargs):
        raise AssertionError("multipart parser should not spool file")

    monkeypatch.setattr(
        starlette.formparsers,
        "SpooledTemporaryFile",
        fail_if_multipart_spools_file,
    )

    status, payload = _post_upload_asgi(
        tmp_path,
        headers=[
            (b"content-type", b"multipart/form-data; boundary=x"),
            (b"content-length", content_length),
        ],
    )

    assert status == 400
    assert payload["detail"] == "Invalid Content-Length"


def test_upload_allows_multipart_overhead_when_file_is_within_limit(
    tmp_path, monkeypatch
) -> None:
    content = _csv_bytes(tmp_path, [REQUIRED_ROW])
    monkeypatch.setattr(server_module, "MAX_UPLOAD_BYTES", len(content))
    monkeypatch.setattr(server_module, "MAX_REQUEST_BYTES", len(content) + 4096)
    client = _client(tmp_path)

    response = client.post(
        "/api/upload",
        data={"batch_id": "week-near-limit"},
        files={"file": ("requests.csv", content, "text/csv")},
    )

    assert response.status_code == 200
    assert response.json()["batch"]["batch_id"] == "week-near-limit"


def test_streaming_copy_rejects_files_over_max_upload_size(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(server_module, "MAX_UPLOAD_BYTES", 8)

    upload = type("Upload", (), {"file": io.BytesIO(b"012345678")})()
    target = tmp_path / "upload.csv"

    with pytest.raises(server_module.HTTPException) as exc_info:
        server_module._copy_upload_to_path(upload, target)

    assert exc_info.value.status_code == 413
    assert exc_info.value.detail == "Upload too large"


def test_index_returns_200_without_static_frontend(tmp_path) -> None:
    response = _client(tmp_path).get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
