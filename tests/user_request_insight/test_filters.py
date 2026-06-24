from user_request_insight.filters import (
    classify_filter_reason,
    is_real_user_request,
    normalize_text,
)


def test_normalizes_text() -> None:
    assert normalize_text("  Hello   WORLD  ") == "hello world"
    assert normalize_text("\nHello\t\tWORLD\n") == "hello world"
    assert normalize_text(None) == ""


def test_filters_empty_and_low_information_inputs() -> None:
    assert classify_filter_reason("") == "empty"
    assert classify_filter_reason("hi") == "low_information"
    assert classify_filter_reason("yes") == "low_information"
    assert classify_filter_reason("1") == "low_information"
    assert classify_filter_reason("帮我") == "low_information"
    assert not is_real_user_request("help me")


def test_filters_image_and_video_system_templates() -> None:
    assert (
        classify_filter_reason(
            "please extract the main content of this image and generate a combined object for me."
        )
        == "system_template"
    )
    assert (
        classify_filter_reason("extract main content of image and generate combined object")
        == "system_template"
    )
    assert (
        classify_filter_reason(
            "help me extract an emote from the video and generate a character animation."
        )
        == "system_template"
    )
    assert (
        classify_filter_reason("extract an action from the video and generate a character animation")
        == "system_template"
    )
    assert (
        classify_filter_reason(
            "please extract an action from the video and generate a character animation?"
        )
        == "system_template"
    )
    assert classify_filter_reason("请提取这张图片的主体内容并生成组合物") == "system_template"
    assert classify_filter_reason("帮我从视频里提取一个动作并生成角色动画") == "system_template"
    assert classify_filter_reason("帮我从视频里提取一个动作并生成角色动画？") == "system_template"


def test_keeps_real_questions() -> None:
    assert is_real_user_request("How do creators use visual programming to distribute equipment?")
    assert is_real_user_request("为什么试玩一分钟后检测报告显示有风险？")
    assert classify_filter_reason("我想做一个闯关玩法，怎么让怪物按路线巡逻？") is None


def test_keeps_real_questions_that_mention_template_terms() -> None:
    assert is_real_user_request("How do I make character animation smoother in my UGC level?")
    assert is_real_user_request(
        "Can the model identify the main content of the image and explain it to me?"
    )
    assert is_real_user_request(
        "Can you analyze the main content of this image and generate a short explanation?"
    )
    assert is_real_user_request(
        "How do I extract action from video while keeping character animation smooth?"
    )
    assert is_real_user_request(
        "How do I extract main content of image and generate combined object without losing details?"
    )
    assert is_real_user_request(
        "What is the best way to extract main content of image and generate combined object"
    )
    assert is_real_user_request(
        "I want to extract main content of image and generate combined object for my level"
    )
    assert is_real_user_request(
        "Could you help me extract action from video while keeping character animation smooth"
    )
    assert is_real_user_request(
        "Can you extract main content of image and generate combined object for me"
    )
    assert is_real_user_request(
        "Can you help me extract action from video while keeping character animation smooth"
    )
    assert is_real_user_request("视频里的动作不流畅，怎么优化角色动画？")
    assert is_real_user_request("图片主体内容识别失败怎么办？")
    assert is_real_user_request("我想根据图片主体内容生成玩法说明，应该怎么写？")
    assert is_real_user_request("我从视频里提取动作后角色动画不流畅，怎么优化？")
    assert is_real_user_request("如何提取图片主体内容并生成组合物但保持比例？")
