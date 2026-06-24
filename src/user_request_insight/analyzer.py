"""Deterministic v1 heuristics for cluster insight enrichment."""

from __future__ import annotations

from dataclasses import replace

from user_request_insight.models import ClusterSummary, Opportunity, SolutionPath


def infer_cluster(cluster: ClusterSummary) -> tuple[str, str, SolutionPath, str]:
    """Infer a readable cluster card from keywords and representative questions."""
    text = _cluster_signal_text(cluster)

    if _has_strong_technical_performance_signal(text):
        return (
            "性能诊断与风险定位",
            "用户想快速定位性能、检测或风险问题的成因，并获得可以直接执行的修复建议。",
            "code",
            "一级",
        )

    if _contains_any(text, ["装备", "可视化编程", "积木", "数组", "变量", "visual programming", "array"]):
        return (
            "可视化编程蓝图",
            "用户需要把装备、变量、数组和积木逻辑转成清晰可复用的编辑器配置方案。",
            "model",
            "一级",
        )

    if _has_creator_growth_signal(text):
        return (
            "创作者成长诊断",
            "用户想理解地图没人玩或评分曝光不佳的原因，并获得可操作的成长和运营改进路径。",
            "ops_config",
            "二级",
        )

    if _contains_any(text, ["生成", "素材", "组合物", "道具", "资产", "generate", "asset", "object"]):
        return (
            "可编辑资产生成",
            "用户希望用更低成本生成素材、道具或组合物，并保留后续编辑和复用空间。",
            "product_feature",
            "二级",
        )

    if _has_editor_ops_signal(text):
        return (
            "编辑器配置与权限指引",
            "用户需要明确编辑器配置、权限或白名单规则，并获得可直接照做的操作指引。",
            "ops_config",
            "二级",
        )

    return (
        "通用问题理解",
        "用户需要系统理解当前问题，并把模糊诉求整理成可回答、可执行的下一步。",
        "model",
        "三级",
    )


def analyze_clusters(clusters: list[ClusterSummary]) -> tuple[list[ClusterSummary], list[Opportunity]]:
    analyzed: list[ClusterSummary] = []
    opportunities: list[Opportunity] = []

    for cluster in clusters:
        name, underlying_need, solution_path, priority = infer_cluster(cluster)
        enriched = replace(
            cluster,
            name=name,
            underlying_need=underlying_need,
            solution_path=solution_path,
            priority=priority,
        )
        analyzed.append(enriched)
        opportunities.append(
            Opportunity(
                title=_opportunity_title(name),
                evidence_count=cluster.rows,
                solution_path=solution_path,
                priority=priority,
                description=underlying_need,
                evidence_questions=_evidence_questions(cluster),
                cluster_id=enriched.cluster_id,
                cluster_name=enriched.name,
            )
        )

    return analyzed, opportunities


def _cluster_signal_text(cluster: ClusterSummary) -> str:
    parts = list(cluster.keywords)
    parts.extend(_representative_question_texts(cluster))
    return " ".join(str(part) for part in parts).lower()


def _contains_any(text: str, needles: list[str]) -> bool:
    return any(needle.lower() in text for needle in needles)


def _has_creator_growth_signal(text: str) -> bool:
    return _contains_any(
        text,
        ["创作者", "没人玩", "曝光", "地图质量", "评分", "推荐", "creator", "exposure"],
    )


def _has_editor_ops_signal(text: str) -> bool:
    return _contains_any(
        text,
        ["编辑器", "权限", "白名单", "配置", "设置", "发布", "whitelist", "permission"],
    )


def _has_strong_technical_performance_signal(text: str) -> bool:
    direct_terms = ["性能", "卡顿", "检测报告", "性能检测", "performance"]
    failure_terms = ["error", "failed"]
    failure_context_terms = ["performance", "report", "检测", "性能", "报告"]
    return _contains_any(text, direct_terms) or (
        _contains_any(text, failure_terms) and _contains_any(text, failure_context_terms)
    )


def _evidence_questions(cluster: ClusterSummary, limit: int = 5) -> list[str]:
    return _representative_question_texts(cluster, limit=limit)


def _representative_question_texts(
    cluster: ClusterSummary, limit: int | None = None
) -> list[str]:
    questions: list[str] = []
    representatives = cluster.representative_questions
    if limit is not None:
        representatives = representatives[:limit]
    for representative in representatives:
        question = representative.get("question") or representative.get("content")
        if question is None:
            continue
        questions.append(str(question))
    return questions


def _opportunity_title(name: str) -> str:
    if name in {"可编辑资产生成"}:
        return f"{name}能力"
    return f"{name}助手"
