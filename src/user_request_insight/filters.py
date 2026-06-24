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

def _has_any(text: str, terms: tuple[str, ...]) -> bool:
    return any(term in text for term in terms)


def _is_system_template(text: str) -> bool:
    english_image_template = (
        "please extract" in text
        and "main content" in text
        and _has_any(text, ("this image", "image"))
        and _has_any(text, ("combined object", "generate"))
    )
    english_video_template = (
        "extract" in text
        and _has_any(text, ("emote", "action"))
        and "video" in text
        and "character animation" in text
    )
    chinese_image_template = (
        "提取" in text
        and "图片" in text
        and "主体内容" in text
        and _has_any(text, ("组合物", "生成"))
    )
    chinese_video_template = (
        "视频" in text
        and "提取" in text
        and _has_any(text, ("动作", "表情"))
        and _has_any(text, ("角色动画", "动画"))
    )
    return (
        english_image_template
        or english_video_template
        or chinese_image_template
        or chinese_video_template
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
    if _is_system_template(text):
        return "system_template"
    return None


def is_real_user_request(content: object) -> bool:
    """Return whether content is a real user request for insight analysis."""
    return classify_filter_reason(content) is None
