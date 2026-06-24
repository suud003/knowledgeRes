"""CSV processor for weekly user request insight batches."""

from __future__ import annotations

import ast
from collections import Counter
from pathlib import Path
from typing import TypedDict

import pandas as pd

from user_request_insight.filters import classify_filter_reason, normalize_text
from user_request_insight.models import BatchSummary, ProcessedDataset, RequestRecord, SolutionPath


REQUIRED_COLUMNS = [
    "dt",
    "dteventtime",
    "uid",
    "vopenid",
    "competency_tag_v2",
    "locallang",
    "sceneid",
    "chatsubscene",
    "intent",
    "content",
]


class ProcessingError(ValueError):
    """Raised when uploaded request data cannot be processed."""


class _PendingRecord(TypedDict):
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


def _is_emptyish(raw: object) -> bool:
    if raw is None:
        return True
    try:
        if pd.isna(raw):
            return True
    except (TypeError, ValueError):
        pass
    return str(raw).strip() in {"", r"\N"}


def _stringify(value: object) -> str:
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass
    return str(value)


def parse_intent(raw: object) -> list[str]:
    """Parse a raw intent cell into a list of intent tokens."""
    if _is_emptyish(raw):
        return [r"\N"]

    text = str(raw).strip()
    if text.startswith("[") and text.endswith("]"):
        try:
            parsed = ast.literal_eval(text)
        except (SyntaxError, ValueError):
            return [text]
        if isinstance(parsed, list):
            return [str(item).strip() for item in parsed if str(item).strip()]
        return [text]
    return [text]


def intent_leaf(raw: object) -> str:
    """Return a deterministic multi-tag leaf key for a raw intent value."""
    parts = parse_intent(raw)
    if parts == [r"\N"]:
        return r"\N"

    leaves = {
        part.strip()
        for part in parts
        if part.strip() and part.strip().lower() != "intent" and part.strip() != r"\N"
    }
    if not leaves:
        return "intent_only"
    return "+".join(sorted(leaves))


def validate_columns(df: pd.DataFrame) -> None:
    """Validate that the upload contains every required source column."""
    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        raise ProcessingError(f"Missing required columns: {', '.join(missing)}")


def product_category(intent: str, text: str) -> str:
    combined = f"{intent} {text}".lower()
    if _has_any(combined, ("modgen", "generate", "combining", "combine", "组合物", "拼装", "道具")):
        return "组合物生成/拼装创作"
    if _has_any(combined, ("search", "recommend", "素材", "搜索", "推荐")):
        return "素材搜索/推荐"
    if _has_any(combined, ("animation", "action", "emote", "动作", "动画", "角色")):
        return "动作提取/角色动画"
    if _has_any(
        combined,
        ("risk", "report", "error", "failed", "检测报告", "风险", "试玩", "报错", "失败", "异常"),
    ):
        return "检测诊断/风险报告"
    if _has_any(
        combined,
        (
            "editor",
            "rule",
            "config",
            "setting",
            "permission",
            "editor_rules",
            "编辑器",
            "规则",
            "配置",
            "设置",
            "发布",
            "权限",
            "白名单",
        ),
    ):
        return "编辑器操作/规则咨询"
    if _has_any(combined, ("visual programming", "可视化编程", "编辑器", "规则", "装备")):
        return "知识问答/规则查询"
    if intent == "qa" or _has_any(combined, ("how", "what", "why", "如何", "怎么", "为什么")):
        return "知识问答/规则查询"
    return "其他/未归类"


def tendency_cluster(intent: str, text: str) -> str:
    combined = f"{intent} {text}".lower()
    if _has_any(combined, ("visual programming", "可视化编程", "装备", "配置")):
        return "可视化编程与装备配置"
    if _has_any(combined, ("performance", "optimize", "load", "性能", "负载", "优化", "卡顿")):
        return "性能负载与优化"
    if _has_any(combined, ("modgen", "generate", "combining", "combine", "组合物", "道具", "资产")):
        return "组合物/道具资产生成"
    if intent == "qa" or _has_any(combined, ("rule", "editor", "规则", "问答", "编辑器", "概念")):
        return "规则问答与编辑器概念"
    return "其他长尾诉求"


def solution_path_for(category: str, cluster: str) -> SolutionPath:
    if category == "检测诊断/风险报告":
        return "code"
    if category == "编辑器操作/规则咨询":
        return "ops_config"
    if cluster in {"可视化编程与装备配置", "组合物/道具资产生成"}:
        return "model"
    if cluster == "性能负载与优化":
        return "code"
    if category in {"知识问答/规则查询", "素材搜索/推荐"}:
        return "product_feature"
    return "product_feature"


def priority_for(row_count_hint: int, path: SolutionPath) -> str:
    if row_count_hint >= 1000 or path == "code":
        return "一级"
    if path in {"model", "product_feature"}:
        return "二级"
    return "三级"


def process_csv(path: Path, batch_id: str) -> ProcessedDataset:
    df = pd.read_csv(path, encoding="utf-8-sig")
    validate_columns(df)

    pending_records: list[_PendingRecord] = []
    filtered_counts: Counter[str] = Counter()

    for row_id, row in df.iterrows():
        content = _stringify(row["content"])
        filter_reason = classify_filter_reason(content)
        if filter_reason is not None:
            filtered_counts[filter_reason] += 1
            continue

        content_norm = normalize_text(content)
        leaf = intent_leaf(row["intent"])
        category = product_category(leaf, content_norm)
        cluster = tendency_cluster(leaf, content_norm)
        path_value = solution_path_for(category, cluster)

        # V1 keeps row_id as the analysis DTO provenance; storage/API can add richer source fields.
        pending_records.append(
            {
                "row_id": int(row_id),
                "content": content,
                "content_norm": content_norm,
                "competency_tag_v2": _stringify(row["competency_tag_v2"]),
                "locallang": _stringify(row["locallang"]),
                "sceneid": _stringify(row["sceneid"]),
                "chatsubscene": _stringify(row["chatsubscene"]),
                "intent_leaf": leaf,
                "product_category": category,
                "tendency_cluster": cluster,
                "user_need_theme": cluster,
                "solution_path": path_value,
            }
        )

    real_count_hint = len(pending_records)
    records = [
        _request_record_from_pending(
            pending_record,
            priority_for(real_count_hint, pending_record["solution_path"]),
        )
        for pending_record in pending_records
    ]

    date_values = df["dt"].dropna().astype(str)
    batch = BatchSummary(
        batch_id=batch_id,
        raw_rows=int(len(df)),
        real_rows=len(records),
        filtered_rows=sum(filtered_counts.values()),
        date_min=date_values.min() if not date_values.empty else "",
        date_max=date_values.max() if not date_values.empty else "",
    )
    return ProcessedDataset(
        batch=batch,
        requests=records,
        filtered_counts=dict(filtered_counts),
    )


def _request_record_from_pending(pending_record: _PendingRecord, priority: str) -> RequestRecord:
    return RequestRecord(
        row_id=pending_record["row_id"],
        content=pending_record["content"],
        content_norm=pending_record["content_norm"],
        competency_tag_v2=pending_record["competency_tag_v2"],
        locallang=pending_record["locallang"],
        sceneid=pending_record["sceneid"],
        chatsubscene=pending_record["chatsubscene"],
        intent_leaf=pending_record["intent_leaf"],
        product_category=pending_record["product_category"],
        tendency_cluster=pending_record["tendency_cluster"],
        user_need_theme=pending_record["user_need_theme"],
        solution_path=pending_record["solution_path"],
        priority=priority,
    )


def _has_any(text: str, terms: tuple[str, ...]) -> bool:
    return any(term in text for term in terms)
