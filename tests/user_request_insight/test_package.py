from user_request_insight import __version__


def test_package_exports_version() -> None:
    assert __version__ == "0.1.0"


def test_cli_entry_target_is_importable() -> None:
    from user_request_insight.server import main

    assert callable(main)
