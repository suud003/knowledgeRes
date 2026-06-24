from __future__ import annotations

from user_request_insight.clustering import cluster_questions, safe_cluster_count
from user_request_insight.models import RequestRecord


def record(
    row_id,
    content,
    category="知识问答/规则查询",
    cluster="规则问答与编辑器概念",
    solution_path="model",
    priority="二级",
) -> RequestRecord:
    return RequestRecord(
        row_id=row_id,
        content=content,
        content_norm=content,
        competency_tag_v2="wow",
        locallang="zh",
        sceneid="scene",
        chatsubscene="chat",
        intent_leaf="qa",
        product_category=category,
        tendency_cluster=cluster,
        user_need_theme="编辑器规则理解",
        solution_path=solution_path,
        priority=priority,
    )


def test_cluster_questions_assigns_ids_and_representatives() -> None:
    records = [
        record(1, "如何用可视化编程分发装备"),
        record(2, "遍历数组积木是什么"),
        record(3, "为什么性能检测显示风险"),
        record(4, "怎么优化性能负载"),
    ]

    clustered, summaries = cluster_questions(records, cluster_count=2)

    assert len(clustered) == 4
    assert len(summaries) == 2
    assert all(item.problem_cluster_id is not None for item in clustered)
    assert all(item.problem_cluster_name for item in clustered)
    assert all(summary.representative_questions for summary in summaries)


def test_cluster_questions_handles_empty_input() -> None:
    assert cluster_questions([]) == ([], [])


def test_cluster_questions_handles_single_record() -> None:
    clustered, summaries = cluster_questions([record(1, "如何发布玩法")])

    assert len(clustered) == 1
    assert clustered[0].problem_cluster_id == 1
    assert clustered[0].problem_cluster_name == "问题簇 1"
    assert len(summaries) == 1
    assert summaries[0].rows == 1


def test_safe_cluster_count_clamps_requested_count() -> None:
    assert safe_cluster_count(0, 12) == 0
    assert safe_cluster_count(1, 12) == 1
    assert safe_cluster_count(4, 12) == 4
    assert safe_cluster_count(4, 0) == 1
    assert safe_cluster_count(4, -3) == 1
    assert safe_cluster_count(4, 2) == 2
