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


def _contains_all(text: str, phrases: tuple[str, ...]) -> bool:
    return all(phrase in text for phrase in phrases)


def _has_any(text: str, terms: tuple[str, ...]) -> bool:
    return any(term in text for term in terms)


def _is_question_like(text: str) -> bool:
    return (
        text.endswith("?")
        or text.endswith("？")
        or text.startswith(
            (
                "what ",
                "why ",
                "where ",
                "when ",
                "which ",
                "who ",
                "how ",
                "can i ",
                "can we ",
                "could ",
                "would ",
                "is there ",
                "do i ",
                "does ",
                "i want ",
                "i need ",
                "we want ",
                "we need ",
                "should ",
            )
        )
        or _has_any(text, ("can you analyze", "怎么", "如何", "为什么", "怎么办"))
    )


def _is_video_template_command(text: str) -> bool:
    return (
        text.startswith(("extract ", "please extract ", "help me extract "))
        or "help me extract" in text
        or text.startswith(("帮我", "请"))
        or "帮我从视频里提取" in text
    )


def _is_image_template_command(text: str) -> bool:
    return text.startswith(("extract ", "please extract ", "请提取"))


def _is_system_template(text: str) -> bool:
    english_image_template = (
        _contains_all(text, ("extract", "main content"))
        and _has_any(text, ("this image", "image"))
        and _has_any(text, ("combined object", "combine objects"))
        and (not _is_question_like(text) or _is_image_template_command(text))
    )
    english_video_template = (
        "extract" in text
        and _has_any(text, ("emote", "action"))
        and "video" in text
        and "character animation" in text
        and _is_video_template_command(text)
        and not _is_question_like(text)
    )
    chinese_image_template = (
        _contains_all(text, ("提取", "图片", "主体内容"))
        and _has_any(text, ("组合物", "组合对象"))
        and (not _is_question_like(text) or _is_image_template_command(text))
    )
    chinese_video_template = (
        "视频" in text
        and "提取" in text
        and _has_any(text, ("动作", "表情"))
        and _has_any(text, ("角色动画", "动画"))
        and _is_video_template_command(text)
        and not _is_question_like(text)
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
