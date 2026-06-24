from __future__ import annotations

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
        )
    ]

    store.save_dataset(dataset("week-1"), clusters=clusters, opportunities=opportunities)

    loaded = store.load_dataset("week-1")
    assert loaded["clusters"][0]["name"] == "Editor setup"
    assert loaded["clusters"][0]["keywords"] == ["editor", "access"]
    assert loaded["opportunities"][0]["title"] == "Improve editor access guidance"
    assert loaded["opportunities"][0]["solution_path"] == "ops_config"


def test_store_lists_multiple_batches_in_reverse_order(tmp_path) -> None:
    store = InsightStore(tmp_path)

    store.save_dataset(dataset("week-1"), clusters=[], opportunities=[])
    store.save_dataset(dataset("week-2"), clusters=[], opportunities=[])

    assert [batch["batch_id"] for batch in store.list_batches()] == ["week-2", "week-1"]


@pytest.mark.parametrize(
    "batch_id", ["../escape", "nested/week-1", r"nested\week-1", ".."]
)
def test_store_rejects_invalid_batch_ids_without_writing_outside_root(
    tmp_path, batch_id: str
) -> None:
    store = InsightStore(tmp_path / "store")

    with pytest.raises(ValueError, match="Invalid batch_id"):
        store.save_dataset(dataset(batch_id), clusters=[], opportunities=[])

    assert not (tmp_path / "escape").exists()
    assert not (tmp_path / "store" / "batches" / "nested").exists()
