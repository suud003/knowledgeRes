"""Snapshot storage for user request insight batches."""

from __future__ import annotations

import json
import re
from pathlib import Path

from user_request_insight.models import ClusterSummary, Opportunity, ProcessedDataset


DEFAULT_STORE_DIR = Path("data/raw/user_request_insight_workbench")
_BATCH_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
_WINDOWS_RESERVED_DEVICE_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{index}" for index in range(1, 10)),
    *(f"LPT{index}" for index in range(1, 10)),
}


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
            payload = json.load(handle)
        if isinstance(payload, dict):
            _backfill_opportunity_cluster_identity(payload)
        return payload

    def list_batches(self) -> list[dict[str, object]]:
        summaries = []
        for dataset_path in sorted(
            self.batches_dir.glob("*/dataset.json"), reverse=True
        ):
            try:
                with dataset_path.open("r", encoding="utf-8") as handle:
                    payload = json.load(handle)
            except json.JSONDecodeError:
                continue
            if not isinstance(payload, dict):
                continue
            batch = payload.get("batch")
            if not isinstance(batch, dict):
                continue
            summaries.append(batch)
        return summaries

    @staticmethod
    def _validate_batch_id(batch_id: str) -> None:
        if (
            batch_id in {".", ".."}
            or batch_id.endswith(".")
            or not _BATCH_ID_PATTERN.fullmatch(batch_id)
            or batch_id.split(".", 1)[0].upper() in _WINDOWS_RESERVED_DEVICE_NAMES
        ):
            raise ValueError(f"Invalid batch_id: {batch_id!r}")


def _backfill_opportunity_cluster_identity(payload: dict[str, object]) -> None:
    clusters = payload.get("clusters")
    opportunities = payload.get("opportunities")
    if not isinstance(clusters, list) or not isinstance(opportunities, list):
        return

    for index, opportunity in enumerate(opportunities):
        if not isinstance(opportunity, dict) or index >= len(clusters):
            continue
        cluster = clusters[index]
        if not isinstance(cluster, dict):
            continue
        if "cluster_id" not in opportunity and "cluster_id" in cluster:
            opportunity["cluster_id"] = cluster["cluster_id"]
        if "cluster_name" not in opportunity and "name" in cluster:
            opportunity["cluster_name"] = cluster["name"]
