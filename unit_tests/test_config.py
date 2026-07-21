from pathlib import Path

import pytest

from cs_auto.config import Settings, load_settings
from cs_auto.models import AutomationCase


def test_load_settings_expands_environment(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("CS_ACCESS_PASSWORD", "secret-value")
    config = tmp_path / "settings.yaml"
    config.write_text(
        "base_url: http://example.test/\n"
        "access_password: ${CS_ACCESS_PASSWORD}\n"
        "browser: chromium\n"
        "headless: true\n",
        encoding="utf-8",
    )

    settings = load_settings(config)

    assert settings.base_url == "http://example.test/"
    assert settings.access_password == "secret-value"
    assert settings.headless is True


def test_missing_required_environment_variable_is_rejected(tmp_path: Path):
    config = tmp_path / "settings.yaml"
    config.write_text(
        "base_url: http://example.test/\naccess_password: ${MISSING_PASSWORD}\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="MISSING_PASSWORD"):
        load_settings(config)


def test_case_requires_question_for_chat_kind():
    with pytest.raises(ValueError, match="question"):
        AutomationCase(
            case_id="AUTO-001",
            title="missing question",
            kind="chat",
        )


def test_settings_normalize_base_url():
    settings = Settings(base_url="http://example.test", access_password="x")
    assert settings.base_url == "http://example.test/"
