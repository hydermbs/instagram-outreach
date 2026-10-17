from __future__ import annotations

import json

import pytest

from outreach.config.settings import Settings


def _settings() -> Settings:
    return Settings(_env_file=None)


def test_nested_delimiter_and_url_encoding(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OUTREACH_DB__HOST", "db.example")
    monkeypatch.setenv("OUTREACH_DB__PORT", "3307")
    monkeypatch.setenv("OUTREACH_DB__USER", "u")
    monkeypatch.setenv("OUTREACH_DB__PASSWORD", "p@ss w/ord")
    monkeypatch.setenv("OUTREACH_DB__NAME", "mydb")

    settings = _settings()
    url = settings.db.sqlalchemy_url

    assert settings.db.host == "db.example"
    assert "db.example:3307/mydb" in url
    assert "p%40ss+w%2Ford" in url  # @ space / are URL-encoded


def test_db_url_takes_precedence(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OUTREACH_DB__URL", "mysql+pymysql://explicit/url")
    monkeypatch.setenv("OUTREACH_DB__HOST", "ignored")
    assert _settings().db.sqlalchemy_url == "mysql+pymysql://explicit/url"


def test_provider_list_parsing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OUTREACH_SEARCH__PROVIDERS", "serper, custom_google ,serpapi")
    assert _settings().search.providers == ["serper", "custom_google", "serpapi"]


def test_double_nested_delimiter(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OUTREACH_SEARCH__CUSTOM_GOOGLE__HEADLESS", "false")
    assert _settings().search.custom_google.headless is False


def test_redacted_dict_hides_every_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OUTREACH_LLM__API_KEY", "super-secret-key")
    monkeypatch.setenv("OUTREACH_DB__PASSWORD", "db-password")

    redacted = _settings().redacted_dict()
    dumped = json.dumps(redacted, default=str)

    assert "super-secret-key" not in dumped
    assert "db-password" not in dumped
    assert redacted["llm"]["api_key"] == "***"
    assert redacted["search"]["serper_api_key"] is None


def test_validate_runtime_reports_missing_llm(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OUTREACH_LLM__PROVIDER", "anthropic")
    problems = _settings().validate_runtime()
    assert any("LLM__API_KEY" in problem for problem in problems)
    assert any("LLM__MODEL" in problem for problem in problems)


def test_validate_runtime_reports_email(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OUTREACH_LLM__MODEL", "some-model")
    monkeypatch.setenv("OUTREACH_LLM__API_KEY", "k")
    monkeypatch.setenv("OUTREACH_EMAIL__PROVIDER", "resend")
    problems = _settings().validate_runtime()
    assert any("FROM_ADDRESS" in problem for problem in problems)
    assert any("RESEND_API_KEY" in problem for problem in problems)
