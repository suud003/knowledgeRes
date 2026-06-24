"""Snapshot storage for user request insight batches."""

from __future__ import annotations

import json
from pathlib import Path

from user_request_insight.models import ClusterSummary, Opportunity, ProcessedDataset


DEFAULT_STORE_DIR = Path("data/raw/user_request_insight_workbench")


class InsightStore:
    def __init__(self, root: Path = DEFAULT_STORE_DIR) -> None:
        self.root = root
        self.batches_dir = self.root / "batches"
        self.batches_dir.mkdir(parents=True, exist_ok=True)

    def batch_dir(self, batch_id: str) -> Path:
        self._validate_batch_id(batch_id)
        return self.batches_dir / batch_id

    def save_dataset(
        self,
        dataset: ProcessedDataset,
        clusters: list[ClusterSummary],
        opportunities: list[Opportunity],
    ) -> None:
        target_dir = self.batch_dir(dataset.batch.batch_id)
        target_dir.mkdir(parents=True, exist_ok=True)
        payload = dataset.to_dict()
        payload["clusters"] = [cluster.to_dict() for cluster in clusters]
        payload["opportunities"] = [
            opportunity.to_dict() for opportunity in opportunities
        ]
        with (target_dir / "dataset.json").open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)

    def load_dataset(self, batch_id: str) -> dict[str, object]:
        with (self.batch_dir(batch_id) / "dataset.json").open(
            "r", encoding="utf-8"
        ) as handle:
            return json.load(handle)

    def list_batches(self) -> list[dict[str, object]]:
        summaries = []
        for dataset_path in sorted(
            self.batches_dir.glob("*/dataset.json"), reverse=True
        ):
            with dataset_path.open("r", encoding="utf-8") as handle:
                payload = json.load(handle)
            summaries.append(payload["batch"])
        return summaries

    @staticmethod
    def _validate_batch_id(batch_id: str) -> None:
        if (
            not batch_id
            or ".." in batch_id
            or "/" in batch_id
            or "\\" in batch_id
        ):
            raise ValueError(f"Invalid batch_id: {batch_id!r}")
