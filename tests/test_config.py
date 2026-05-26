from __future__ import annotations

import pytest

from read_slack_messages import config
from read_slack_messages.message_utils import normalize_event_text, should_handle_event
from read_slack_messages.slack_tokens import _upsert_export


@pytest.fixture(autouse=True)
def clear_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in [
        "SLACK_APP_TOKEN",
        "SLACK_ACCESS_TOKEN",
        "SLACK_BOT_TOKEN",
        "SLACK_REFRESH_TOKEN",
        "SLACK_CLIENT_ID",
        "SLACK_CLIENT_SECRET",
        "SLACK_PERSIST_TOKENS_TO_BASHRC",
        "GEMINI_API_KEY",
        "GEMINI_TOKEN",
        "GEMINI_MODEL",
    ]:
        monkeypatch.delenv(name, raising=False)


def test_load_settings_sources_bashrc_when_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        config,
        "_load_from_bashrc",
        lambda _names: {
            "SLACK_APP_TOKEN": "xapp-test",
            "SLACK_ACCESS_TOKEN": "xoxb-test",
            "GEMINI_API_KEY": "gemini-test",
        },
    )

    settings = config.load_settings()

    assert settings.slack_app_token == "xapp-test"
    assert settings.slack_access_token == "xoxb-test"
    assert settings.gemini_api_key == "gemini-test"


def test_load_settings_supports_alias_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SLACK_APP_TOKEN", "xapp-test")
    monkeypatch.setenv("SLACK_BOT_TOKEN", "xoxb-test")
    monkeypatch.setenv("GEMINI_TOKEN", "gemini-test")

    settings = config.load_settings()

    assert settings.slack_access_token == "xoxb-test"
    assert settings.gemini_api_key == "gemini-test"


def test_load_settings_raises_for_missing_required_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "_load_from_bashrc", lambda _names: {})

    with pytest.raises(RuntimeError, match="Missing required environment variables"):
        config.load_settings()


def test_normalize_event_text_removes_mentions() -> None:
    text = "<@U123>   please   check   <@U999>   this"

    assert normalize_event_text(text, "U123") == "please check this"


def test_should_handle_event_filters_bot_and_self_messages() -> None:
    assert should_handle_event(
        {"type": "message", "channel_type": "im", "user": "U123"},
        "U999",
    )
    assert should_handle_event(
        {"type": "message", "channel_type": "app_home", "user": "U123"},
        "U999",
    )
    assert not should_handle_event(
        {"type": "message", "channel_type": "im", "user": "U123", "bot_id": "B1"},
        "U999",
    )
    assert not should_handle_event(
        {"type": "app_mention", "user": "U999"},
        "U999",
    )


def test_upsert_export_replaces_existing_value() -> None:
    content = "export SLACK_ACCESS_TOKEN='old'\nexport OTHER='keep'\n"

    updated = _upsert_export(content, "SLACK_ACCESS_TOKEN", "new")

    assert "export SLACK_ACCESS_TOKEN=new" in updated
    assert "export OTHER='keep'" in updated


def test_upsert_export_appends_missing_value() -> None:
    updated = _upsert_export("", "SLACK_REFRESH_TOKEN", "value")

    assert updated == "export SLACK_REFRESH_TOKEN=value\n"
