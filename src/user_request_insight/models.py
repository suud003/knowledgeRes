"""Structured records for the user request insight pipeline."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Literal


SolutionPath = Literal["code", "model", "ops_config", "product_feature"]


@dataclass(frozen=True)
class BatchSummary:
    batch_id: str
    raw_rows: int
    real_rows: int
    filtered_rows: int
    date_min: str
    date_max: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class RequestRecord:
    row_id: int
    content: str
    content_norm: str
    competency_tag_v2: str
    locallang: str
    sceneid: str
    chatsubscene: str
    intent_leaf: str
    product_category: str
    tendency_cluster: str
    user_need_theme: str
    solution_path: SolutionPath
    priority: str
    filter_reason: str | None = None
    problem_cluster_id: int | None = None
    problem_cluster_name: str | None = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class ClusterSummary:
    cluster_id: int
    name: str
    rows: int
    representative_questions: list[dict[str, object]]
    keywords: list[str] = field(default_factory=list)
    underlying_need: str = ""
    solution_path: SolutionPath = "model"
    priority: str = "三级"

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class Opportunity:
    title: str
    evidence_count: int
    solution_path: SolutionPath
    priority: str
    description: str
    evidence_questions: list[str]
    cluster_id: int | None = None
    cluster_name: str | None = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class ProcessedDataset:
    batch: BatchSummary
    requests: list[RequestRecord]
    filtered_counts: dict[str, int]

    def to_dict(self) -> dict[str, object]:
        return {
            "batch": self.batch.to_dict(),
            "requests": [request.to_dict() for request in self.requests],
            "filtered_counts": dict(self.filtered_counts),
        }
