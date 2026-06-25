from __future__ import annotations

import json

import pytest

from user_request_insight.models import (
    BatchSummary,
    ClusterSummary,
    Opportunity,
    ProcessedDataset,
)
from user_request_insight.storage import InsightStore


def dataset(batch_id: str) -> ProcessedDataset:
    return ProcessedDataset(
        batch=BatchSummary(
            batch_id=batch_id,
            raw_rows=10,
            real_rows=8,
            filtered_rows=2,
            date_min="20260601",
            date_max="20260607",
        ),
        requests=[],
        filtered_counts={"empty": 2},
    )


def test_store_saves_and_lists_batches(tmp_path) -> None:
    store = InsightStore(tmp_path)

    store.save_dataset(dataset("week-1"), clusters=[], opportunities=[])

    batches = store.list_batches()
    assert batches[0]["batch_id"] == "week-1"

    loaded = store.load_dataset("week-1")
    assert loaded["batch"]["raw_rows"] == 10
    assert loaded["filtered_counts"]["empty"] == 2


def test_store_persists_clusters_and_opportunities(tmp_path) -> None:
    store = InsightStore(tmp_path)
    clusters = [
        ClusterSummary(
            cluster_id=1,
            name="Editor setup",
            rows=3,
            representative_questions=[{"question": "How do I configure editor access?"}],
            keywords=["editor", "access"],
        )
    ]
    opportunities = [
        Opportunity(
            title="Improve editor access guidance",
            evidence_count=3,
            solution_path="ops_config",
            priority="second",
            description="Users need clearer editor access setup.",
            evidence_questions=["How do I configure editor access?"],
            cluster_id=1,
            cluster_name="Editor setup",
        )
    ]

    store.save_dataset(dataset("week-1"), clusters=clusters, opportunities=opportunities)

    loaded = store.load_dataset("week-1")
    assert loaded["clusters"][0]["name"] == "Editor setup"
    assert loaded["clusters"][0]["keywords"] == ["editor", "access"]
    assert loaded["opportunities"][0]["title"] == "Improve editor access guidance"
    assert loaded["opportunities"][0]["solution_path"] == "ops_config"
    assert loaded["opportunities"][0]["cluster_id"] == 1
    assert loaded["opportunities"][0]["cluster_name"] == "Editor setup"


def test_load_dataset_backfills_old_opportunity_cluster_identity_by_index(tmp_path) -> None:
    store = InsightStore(tmp_path)
    target_dir = store.batch_dir("week-old")
    target_dir.mkdir(parents=True)
    payload = dataset("week-old").to_dict()
    payload["clusters"] = [
        {
            "cluster_id": 7,
            "name": "Legacy cluster",
            "rows": 3,
            "representative_questions": [],
            "keywords": [],
        }
    ]
    payload["opportunities"] = [
        {
            "title": "Legacy opportunity",
            "evidence_count": 3,
            "solution_path": "model",
            "priority": "second",
            "description": "Stored before cluster identity existed.",
            "evidence_questions": [],
        }
    ]
    (target_dir / "dataset.json").write_text(
        json.dumps(payload, ensure_ascii=False), encoding="utf-8"
    )

    loaded = store.load_dataset("week-old")

    assert loaded["opportunities"][0]["cluster_id"] == 7
    assert loaded["opportunities"][0]["cluster_name"] == "Legacy cluster"


def test_load_dataset_preserves_existing_opportunity_cluster_identity(tmp_path) -> None:
    store = InsightStore(tmp_path)
    target_dir = store.batch_dir("week-existing")
    target_dir.mkdir(parents=True)
    payload = dataset("week-existing").to_dict()
    payload["clusters"] = [
        {
            "cluster_id": 7,
            "name": "Indexed cluster",
            "rows": 3,
            "representative_questions": [],
            "keywords": [],
        }
    ]
    payload["opportunities"] = [
        {
            "title": "Existing opportunity",
            "evidence_count": 3,
            "solution_path": "model",
            "priority": "second",
            "description": "Already has explicit identity.",
            "evidence_questions": [],
            "cluster_id": 42,
            "cluster_name": "Explicit cluster",
        }
    ]
    (target_dir / "dataset.json").write_text(
        json.dumps(payload, ensure_ascii=False), encoding="utf-8"
    )

    loaded = store.load_dataset("week-existing")

    assert loaded["opportunities"][0]["cluster_id"] == 42
    assert loaded["opportunities"][0]["cluster_name"] == "Explicit cluster"


def test_store_round_trips_chinese_text(tmp_path) -> None:
    store = InsightStore(tmp_path)
    clusters = [
        ClusterSummary(
            cluster_id=1,
            name="编辑器权限配置",
            rows=3,
            representative_questions=[{"question": "如何配置编辑器白名单？"}],
            keywords=["编辑器", "白名单"],
        )
    ]
    opportunities = [
        Opportunity(
            title="优化编辑器权限指引",
            evidence_count=3,
            solution_path="ops_config",
            priority="二级",
            description="用户需要更清晰的编辑器权限配置说明。",
            evidence_questions=["如何配置编辑器白名单？"],
        )
    ]

    store.save_dataset(dataset("week-cn"), clusters=clusters, opportunities=opportunities)

    loaded = store.load_dataset("week-cn")
    assert loaded["clusters"][0]["name"] == "编辑器权限配置"
    assert loaded["clusters"][0]["representative_questions"][0]["question"] == "如何配置编辑器白名单？"
    assert loaded["opportunities"][0]["description"] == "用户需要更清晰的编辑器权限配置说明。"


def test_store_lists_multiple_batches_in_reverse_order(tmp_path) -> None:
    store = InsightStore(tmp_path)

    store.save_dataset(dataset("week-1"), clusters=[], opportunities=[])
    store.save_dataset(dataset("week-2"), clusters=[], opportunities=[])

    assert [batch["batch_id"] for batch in store.list_batches()] == ["week-2", "week-1"]


@pytest.mark.parametrize(
    "batch_id",
    [
        "..",
        "../bad",
        "bad/name",
        r"bad\name",
        ".",
        "D:escape",
        "a:b",
        "",
        "NUL",
        "nul",
        "CON",
        "AUX",
        "COM1",
        "LPT9",
        "NUL.txt",
        "week.",
        "week..",
    ],
)
def test_store_rejects_invalid_batch_ids_without_writing_outside_root(
    tmp_path, batch_id: str
) -> None:
    store = InsightStore(tmp_path / "store")

    with pytest.raises(ValueError, match="Invalid batch_id"):
        store.save_dataset(dataset(batch_id), clusters=[], opportunities=[])

    assert not (tmp_path / "escape").exists()
    assert not (tmp_path / "store" / "batches" / "nested").exists()
    assert not (tmp_path / "store" / "batches" / "dataset.json").exists()


def test_list_batches_skips_malformed_and_missing_batch_files(tmp_path) -> None:
    store = InsightStore(tmp_path)
    store.save_dataset(dataset("week-1"), clusters=[], opportunities=[])

    malformed_dir = store.batch_dir("malformed")
    malformed_dir.mkdir()
    (malformed_dir / "dataset.json").write_text("{not json", encoding="utf-8")

    missing_batch_dir = store.batch_dir("missing-batch")
    missing_batch_dir.mkdir()
    (missing_batch_dir / "dataset.json").write_text('{"clusters": []}', encoding="utf-8")

    assert store.list_batches() == [dataset("week-1").batch.to_dict()]
