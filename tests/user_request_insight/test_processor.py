from __future__ import annotations

import csv

import pytest

from user_request_insight.models import ClusterSummary
from user_request_insight.processor import (
    ProcessingError,
    intent_leaf,
    priority_for,
    process_csv,
)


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


def _write_csv(path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(REQUIRED_ROW))
        writer.writeheader()
        writer.writerows(rows)


def test_process_csv_filters_and_derives_request_records(tmp_path) -> None:
    csv_path = tmp_path / "requests.csv"
    _write_csv(
        csv_path,
        [
            REQUIRED_ROW,
            {
                **REQUIRED_ROW,
                "dt": "2026-06-02",
                "content": "hi",
            },
            {
                **REQUIRED_ROW,
                "dt": "2026-06-03",
                "intent": r'["modgen"]',
                "content": "Generate a water well by combining objects.",
            },
        ],
    )

    dataset = process_csv(csv_path, batch_id="week-1")

    assert dataset.batch.batch_id == "week-1"
    assert dataset.batch.raw_rows == 3
    assert dataset.batch.real_rows == 2
    assert dataset.batch.filtered_rows == 1
    assert dataset.requests[0].intent_leaf == "qa"
    assert dataset.requests[0].solution_path == "model"
    assert dataset.requests[0].priority == "二级"
    assert dataset.requests[1].intent_leaf == "modgen"
    assert dataset.requests[1].product_category == "组合物生成/拼装创作"
    assert dataset.requests[1].solution_path == "model"
    assert dataset.filtered_counts == {"low_information": 1}


def test_process_csv_maps_diagnostic_risk_questions_to_code(tmp_path) -> None:
    csv_path = tmp_path / "diagnostic-risk.csv"
    _write_csv(
        csv_path,
        [
            {
                **REQUIRED_ROW,
                "intent": r'["intent", "qa", "editor_rules"]',
                "content": "为什么试玩一分钟后检测报告显示有风险？",
            }
        ],
    )

    dataset = process_csv(csv_path, batch_id="week-ops")

    assert dataset.requests[0].product_category == "检测诊断/风险报告"
    assert dataset.requests[0].solution_path == "code"
    assert dataset.requests[0].priority == "一级"


def test_process_csv_prioritizes_diagnostic_terms_over_generation(tmp_path) -> None:
    csv_path = tmp_path / "diagnostic-generation.csv"
    _write_csv(
        csv_path,
        [
            {
                **REQUIRED_ROW,
                "intent": r'["modgen"]',
                "content": "组合物生成后检测报告显示有风险",
            }
        ],
    )

    dataset = process_csv(csv_path, batch_id="week-diagnostic-generation")

    assert dataset.requests[0].product_category == "检测诊断/风险报告"
    assert dataset.requests[0].solution_path == "code"


def test_process_csv_prioritizes_editor_category_over_config_cluster(tmp_path) -> None:
    csv_path = tmp_path / "editor-config.csv"
    _write_csv(
        csv_path,
        [
            {
                **REQUIRED_ROW,
                "intent": r'["intent", "qa", "editor_rules"]',
                "content": "编辑器里怎么配置发布权限？",
            }
        ],
    )

    dataset = process_csv(csv_path, batch_id="week-editor-config")

    assert dataset.requests[0].product_category == "编辑器操作/规则咨询"
    assert dataset.requests[0].tendency_cluster == "可视化编程与装备配置"
    assert dataset.requests[0].solution_path == "ops_config"


def test_process_csv_uses_batch_real_count_for_priority_hint(tmp_path) -> None:
    csv_path = tmp_path / "high-volume-ops-config.csv"
    rows = [
        {
            **REQUIRED_ROW,
            "uid": f"u{index}",
            "intent": r'["intent", "qa", "editor_rules"]',
            "content": f"为什么试玩一分钟后检测报告显示有风险？ {index}",
        }
        for index in range(1000)
    ]
    _write_csv(csv_path, rows)

    dataset = process_csv(csv_path, batch_id="week-high-volume")

    assert dataset.batch.real_rows == 1000
    assert dataset.requests[0].priority == "一级"
    assert dataset.requests[-1].priority == "一级"


def test_process_csv_keeps_same_path_priority_independent_of_row_order(tmp_path) -> None:
    csv_path = tmp_path / "mixed-order.csv"
    _write_csv(
        csv_path,
        [
            {
                **REQUIRED_ROW,
                "intent": r'["modgen"]',
                "content": "Generate a water well by combining objects.",
            },
            {
                **REQUIRED_ROW,
                "intent": r'["intent", "qa", "editor_rules"]',
                "content": "编辑器里怎么配置发布权限？",
            },
            REQUIRED_ROW,
        ],
    )

    dataset = process_csv(csv_path, batch_id="week-mixed")

    model_priorities = [
        request.priority for request in dataset.requests if request.solution_path == "model"
    ]
    ops_config_priorities = [
        request.priority for request in dataset.requests if request.solution_path == "ops_config"
    ]
    assert model_priorities == ["二级", "二级"]
    assert ops_config_priorities == ["三级"]


def test_process_csv_requires_expected_columns(tmp_path) -> None:
    csv_path = tmp_path / "missing.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["content"])
        writer.writeheader()
        writer.writerow({"content": "如何用可视化编程分发装备？"})

    with pytest.raises(ProcessingError, match="Missing required columns.*dt"):
        process_csv(csv_path, batch_id="week-1")


def test_intent_leaf_combines_non_root_parts() -> None:
    assert intent_leaf(r'["intent", "modgen", "qa"]') == "modgen+qa"
    assert intent_leaf(r'["intent", "qa", "editor_rules"]') == "editor_rules+qa"


def test_priority_for_uses_plan_thresholds() -> None:
    assert priority_for(999, "model") == "二级"
    assert priority_for(1000, "model") == "一级"
    assert priority_for(1, "code") == "一级"
    assert priority_for(999, "ops_config") == "三级"
    assert priority_for(5, "ops_config") == "三级"


def test_cluster_summary_defaults_serialize() -> None:
    summary = ClusterSummary(
        cluster_id=1,
        name="x",
        rows=2,
        representative_questions=[{"content": "q"}],
    )

    assert summary.to_dict() == {
        "cluster_id": 1,
        "name": "x",
        "rows": 2,
        "representative_questions": [{"content": "q"}],
        "keywords": [],
        "underlying_need": "",
        "solution_path": "model",
        "priority": "三级",
    }
