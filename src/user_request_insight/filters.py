"""Deterministic filters for user request insight collection."""

from __future__ import annotations

import re


_WHITESPACE_RE = re.compile(r"\s+")

_LOW_INFORMATION_EXACT = {
    "1",
    "2",
    "3",
    "hello",
    "help",
    "help me",
    "hi",
    "more",
    "no",
    "ok",
    "okay",
    "thanks",
    "thank you",
    "yes",
    "不用",
    "不需要",
    "你好",
    "好的",
    "帮我",
    "是",
    "更多",
    "谢谢",
}

_SYSTEM_TEMPLATE_PHRASES = (
    "extract the main content",
    "combined object",
    "extract an emote",
    "character animation",
    "from the video",
    "请提取这张图片",
    "主体内容",
    "生成组合物",
    "从视频里提取",
    "生成角色动画",
)


def normalize_text(value: object) -> str:
    """Normalize arbitrary content for deterministic rule matching."""
    if value is None:
        return ""
    return _WHITESPACE_RE.sub(" ", str(value).strip()).lower()


def classify_filter_reason(content: object) -> str | None:
    """Return the reason content should be filtered, or None when it is usable."""
    text = normalize_text(content)
    if not text:
        return "empty"
    if text in _LOW_INFORMATION_EXACT:
        return "low_information"
    if any(phrase in text for phrase in _SYSTEM_TEMPLATE_PHRASES):
        return "system_template"
    return None


def is_real_user_request(content: object) -> bool:
    """Return whether content is a real user request for insight analysis."""
    return classify_filter_reason(content) is None
