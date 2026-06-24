from __future__ import annotations

from user_request_insight.analyzer import analyze_clusters
from user_request_insight.models import ClusterSummary


def cluster(
    *,
    name: str = "问题簇 1",
    keywords: list[str] | None = None,
    questions: list[str] | None = None,
    rows: int | None = None,
) -> ClusterSummary:
    question_values = questions or ["如何定位性能检测报告里的风险原因？"]
    return ClusterSummary(
        cluster_id=1,
        name=name,
        rows=rows if rows is not None else len(question_values),
        representative_questions=[
            {"question": question, "count": index + 1}
            for index, question in enumerate(question_values)
        ],
        keywords=keywords or [],
    )


def test_analyze_clusters_adds_need_and_opportunities() -> None:
    performance_cluster = cluster(
        keywords=["性能", "风险"],
        questions=["为什么试玩一分钟后检测报告显示有风险？"],
        rows=12,
    )
    visual_programming_cluster = cluster(
        keywords=["装备", "数组"],
        questions=["如何用可视化编程和数组分发装备？"],
        rows=8,
    )

    analyzed, opportunities = analyze_clusters(
        [performance_cluster, visual_programming_cluster]
    )

    assert all(item.underlying_need for item in analyzed)
    assert analyzed[0].solution_path == "code"
    assert analyzed[0].priority == "一级"
    assert analyzed[1].name == "可视化编程蓝图"
    assert len(opportunities) == 2
    assert opportunities[0].title == "性能诊断与风险定位助手"
    assert "性能" in opportunities[0].title
    assert opportunities[0].evidence_count == 12
    assert opportunities[0].cluster_id == analyzed[0].cluster_id
    assert opportunities[0].cluster_name == analyzed[0].name
    assert opportunities[1].cluster_id == analyzed[1].cluster_id
    assert opportunities[1].cluster_name == analyzed[1].name


def test_analyze_clusters_covers_generation_creator_and_default_categories() -> None:
    generation_cluster = cluster(
        keywords=["生成", "素材", "asset"],
        questions=["帮我生成可编辑素材资产"],
    )
    creator_cluster = cluster(
        keywords=["创作者", "没人玩", "评分"],
        questions=["为什么我的地图没人玩，推荐曝光很少？"],
    )
    unknown_cluster = cluster(
        keywords=["规则"],
        questions=["这个功能是什么意思？"],
    )

    analyzed, _ = analyze_clusters([generation_cluster, creator_cluster, unknown_cluster])

    assert analyzed[0].name == "可编辑资产生成"
    assert analyzed[0].solution_path == "product_feature"
    assert analyzed[0].priority == "二级"
    assert analyzed[1].name == "创作者成长诊断"
    assert analyzed[1].solution_path == "ops_config"
    assert analyzed[1].priority == "二级"
    assert analyzed[2].name == "通用问题理解"
    assert analyzed[2].solution_path == "model"
    assert analyzed[2].priority == "三级"


def test_analyze_clusters_treats_creator_exposure_diagnosis_as_growth_ops() -> None:
    creator_diagnosis_cluster = cluster(
        keywords=["创作者", "曝光", "诊断"],
        questions=["帮创作者生成地图曝光诊断"],
    )

    analyzed, _ = analyze_clusters([creator_diagnosis_cluster])

    assert analyzed[0].name == "创作者成长诊断"
    assert analyzed[0].solution_path == "ops_config"
    assert analyzed[0].priority == "二级"


def test_analyze_clusters_maps_editor_permission_requests_to_ops_config() -> None:
    editor_config_cluster = cluster(
        keywords=["编辑器", "权限", "白名单"],
        questions=["如何设置编辑器权限和白名单"],
    )

    analyzed, _ = analyze_clusters([editor_config_cluster])

    assert analyzed[0].name == "编辑器配置与权限指引"
    assert analyzed[0].solution_path == "ops_config"
    assert analyzed[0].priority == "二级"


def test_analyze_clusters_keeps_true_performance_diagnostic_as_code() -> None:
    performance_cluster = cluster(
        keywords=["性能", "检测", "风险"],
        questions=["性能检测报告显示有风险"],
    )

    analyzed, _ = analyze_clusters([performance_cluster])

    assert analyzed[0].name == "性能诊断与风险定位"
    assert analyzed[0].solution_path == "code"
    assert analyzed[0].priority == "一级"


def test_analyze_clusters_maps_creator_mixed_risk_to_growth_ops() -> None:
    mixed_creator_cluster = cluster(
        keywords=["创作者", "曝光", "风险", "诊断"],
        questions=["创作者曝光风险诊断"],
    )

    analyzed, _ = analyze_clusters([mixed_creator_cluster])

    assert analyzed[0].name == "创作者成长诊断"
    assert analyzed[0].solution_path == "ops_config"
    assert analyzed[0].priority == "二级"


def test_analyze_clusters_maps_editor_mixed_risk_to_ops_config() -> None:
    mixed_editor_cluster = cluster(
        keywords=["编辑器", "权限", "风险"],
        questions=["编辑器权限风险怎么处理"],
    )

    analyzed, _ = analyze_clusters([mixed_editor_cluster])

    assert analyzed[0].name == "编辑器配置与权限指引"
    assert analyzed[0].solution_path == "ops_config"
    assert analyzed[0].priority == "二级"


def test_analyze_clusters_keeps_strong_performance_report_as_code() -> None:
    strong_performance_cluster = cluster(
        keywords=["性能检测", "检测报告", "风险"],
        questions=["性能检测报告显示有风险"],
    )

    analyzed, _ = analyze_clusters([strong_performance_cluster])

    assert analyzed[0].name == "性能诊断与风险定位"
    assert analyzed[0].solution_path == "code"
    assert analyzed[0].priority == "一级"


def test_analyze_clusters_maps_english_editor_failure_to_ops_config() -> None:
    editor_failure_cluster = cluster(
        keywords=["editor", "permission", "failed"],
        questions=["editor permission failed"],
    )

    analyzed, _ = analyze_clusters([editor_failure_cluster])

    assert analyzed[0].name == "编辑器配置与权限指引"
    assert analyzed[0].solution_path == "ops_config"
    assert analyzed[0].priority == "二级"


def test_analyze_clusters_keeps_english_performance_report_failure_as_code() -> None:
    performance_failure_cluster = cluster(
        keywords=["performance", "report", "failed"],
        questions=["performance report failed"],
    )

    analyzed, _ = analyze_clusters([performance_failure_cluster])

    assert analyzed[0].name == "性能诊断与风险定位"
    assert analyzed[0].solution_path == "code"
    assert analyzed[0].priority == "一级"


def test_analyze_clusters_maps_english_editor_risk_failure_to_ops_config() -> None:
    editor_risk_failure_cluster = cluster(
        keywords=["editor", "permission", "risk", "failed"],
        questions=["editor permission risk failed"],
    )

    analyzed, _ = analyze_clusters([editor_risk_failure_cluster])

    assert analyzed[0].name == "编辑器配置与权限指引"
    assert analyzed[0].solution_path == "ops_config"
    assert analyzed[0].priority == "二级"


def test_analyze_clusters_maps_english_creator_risk_failure_to_growth_ops() -> None:
    creator_risk_failure_cluster = cluster(
        keywords=["creator", "exposure", "risk", "failed"],
        questions=["creator exposure risk failed"],
    )

    analyzed, _ = analyze_clusters([creator_risk_failure_cluster])

    assert analyzed[0].name == "创作者成长诊断"
    assert analyzed[0].solution_path == "ops_config"
    assert analyzed[0].priority == "二级"


def test_analyze_clusters_keeps_english_risk_report_failure_as_code() -> None:
    risk_report_failure_cluster = cluster(
        keywords=["risk", "report", "failed"],
        questions=["risk report failed"],
    )

    analyzed, _ = analyze_clusters([risk_report_failure_cluster])

    assert analyzed[0].name == "性能诊断与风险定位"
    assert analyzed[0].solution_path == "code"
    assert analyzed[0].priority == "一级"


def test_analyze_clusters_limits_and_preserves_evidence_questions() -> None:
    questions = [f"代表问题 {index}" for index in range(1, 8)]
    evidence_cluster = cluster(
        keywords=["检测"],
        questions=questions,
        rows=20,
    )

    _, opportunities = analyze_clusters([evidence_cluster])

    assert opportunities[0].evidence_questions == questions[:5]
    assert len(opportunities[0].evidence_questions) == 5


def test_analyze_clusters_infers_from_representatives_after_evidence_cap() -> None:
    questions = [
        "普通规则问题 1",
        "普通规则问题 2",
        "普通规则问题 3",
        "普通规则问题 4",
        "普通规则问题 5",
        "为什么我的地图没人玩，推荐曝光很少？",
    ]
    late_signal_cluster = cluster(
        keywords=["规则"],
        questions=questions,
        rows=6,
    )

    analyzed, opportunities = analyze_clusters([late_signal_cluster])

    assert analyzed[0].name == "创作者成长诊断"
    assert analyzed[0].solution_path == "ops_config"
    assert analyzed[0].priority == "二级"
    assert opportunities[0].evidence_questions == questions[:5]
    assert len(opportunities[0].evidence_questions) == 5


def test_analyze_clusters_does_not_mutate_original_clusters() -> None:
    original = cluster(
        name="原始问题簇",
        keywords=["performance"],
        questions=["performance risk diagnosis"],
    )

    analyzed, _ = analyze_clusters([original])

    assert analyzed[0] is not original
    assert analyzed[0].name == "性能诊断与风险定位"
    assert original.name == "原始问题簇"
    assert original.underlying_need == ""
    assert original.solution_path == "model"
    assert original.priority == "三级"
