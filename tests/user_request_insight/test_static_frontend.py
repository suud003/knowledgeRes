from __future__ import annotations

from pathlib import Path


STATIC_DIR = Path("src/user_request_insight/static")


def _read_static(name: str) -> str:
    return (STATIC_DIR / name).read_text(encoding="utf-8")


def test_static_files_exist_and_are_utf8() -> None:
    for filename in ["index.html", "styles.css", "app.js"]:
        path = STATIC_DIR / filename

        assert path.exists(), f"{filename} should exist"
        path.read_text(encoding="utf-8")


def test_html_contains_required_chinese_text() -> None:
    html = _read_static("index.html")

    for text in [
        "上传 CSV",
        "用户层级",
        "用户意图",
        "解决路径",
        "用户问题专辑",
        "AI 功能机会池",
        "问题簇总览",
    ]:
        assert text in html


def test_html_contains_required_element_ids() -> None:
    html = _read_static("index.html")

    for element_id in [
        "uploadForm",
        "batchId",
        "csvFile",
        "clusterCount",
        "batchFilter",
        "levelFilter",
        "intentFilter",
        "languageFilter",
        "sceneFilter",
        "clusterFilter",
        "solutionFilter",
        "priorityFilter",
        "keywordFilter",
        "questionAlbum",
    ]:
        assert f'id="{element_id}"' in html


def test_javascript_uses_required_api_endpoints_and_escapes_dynamic_text() -> None:
    js = _read_static("app.js")

    assert "/api/upload" in js
    assert "/api/batches" in js
    assert "/api/datasets/" in js
    assert "function escapeHtml" in js or "const escapeHtml" in js
    assert "escapeHtml(" in js


def test_css_contains_responsive_media_query() -> None:
    css = _read_static("styles.css")

    assert "@media" in css
