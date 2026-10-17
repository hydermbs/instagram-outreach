from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from outreach.adapters.search.custom_google import CustomGoogleSearch
from outreach.adapters.search.google_selectors import (
    build_search_url,
    is_block_page,
    parse_results_html,
)
from outreach.config.settings import SearchSettings
from outreach.core.clock import FixedClock
from outreach.core.errors import BlockedError

FIXTURES = Path(__file__).parents[1] / "fixtures" / "search"


def _html(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_parse_normal_page_maps_dedupes_and_unwraps_redirects() -> None:
    results = parse_results_html(_html("google_normal.html"))
    assert [result.url for result in results] == [
        "https://www.instagram.com/jane.yoga/",
        "https://www.instagram.com/portland.flow/",
    ]
    assert results[0].snippet == "Yoga teacher in Portland. DM for classes and schedule."
    assert results[0].position == 1
    assert results[1].position == 2


def test_parse_consent_page_yields_no_results() -> None:
    assert parse_results_html(_html("google_consent.html")) == []


def test_parse_block_page_yields_no_results() -> None:
    assert parse_results_html(_html("google_block.html")) == []


def test_is_block_page_detects_sorry_url_and_markers() -> None:
    assert is_block_page("<html></html>", "https://www.google.com/sorry/index?q=1") is True
    assert is_block_page(_html("google_block.html"), "https://www.google.com/search") is True
    assert is_block_page(_html("google_normal.html"), "https://www.google.com/search") is False


def test_build_search_url_uses_pagination_and_locale() -> None:
    url = build_search_url("site:instagram.com yoga", page=3, num=10, country="gb", language="fr")
    assert "start=20" in url
    assert "num=10" in url
    assert "hl=fr" in url
    assert "gl=gb" in url


def _settings() -> SearchSettings:
    return SearchSettings(
        custom_google={"cooldown_minutes": 30, "min_delay_s": 0, "max_delay_s": 0}
    )


def test_block_raises_and_enters_cooldown(monkeypatch: pytest.MonkeyPatch) -> None:
    clock = FixedClock(datetime(2026, 1, 1, tzinfo=UTC))
    provider = CustomGoogleSearch(_settings(), clock=clock)
    calls = {"render": 0}

    def fake_render(url: str) -> tuple[str, str]:
        calls["render"] += 1
        return _html("google_block.html"), "https://www.google.com/sorry/index"

    monkeypatch.setattr(provider, "_render", fake_render)

    with pytest.raises(BlockedError):
        provider.search("q")
    assert calls["render"] == 1

    # Still inside the cooldown window: refuses without touching the browser.
    with pytest.raises(BlockedError):
        provider.search("q")
    assert calls["render"] == 1


def test_cooldown_expires_after_window(monkeypatch: pytest.MonkeyPatch) -> None:
    clock = FixedClock(datetime(2026, 1, 1, tzinfo=UTC))
    provider = CustomGoogleSearch(_settings(), clock=clock)
    monkeypatch.setattr(
        provider, "_render", lambda url: (_html("google_block.html"), "/sorry/index")
    )
    with pytest.raises(BlockedError):
        provider.search("q")

    clock._instant = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(minutes=31)
    monkeypatch.setattr(
        provider, "_render", lambda url: (_html("google_normal.html"), "https://google.com/search")
    )
    page = provider.search("q")
    assert len(page.results) == 2
