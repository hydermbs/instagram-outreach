"""Custom Google scraper (Playwright sync).

Compliance: this may violate Google's terms of service. It never solves or
bypasses a CAPTCHA, never uses stealth/fingerprint plugins, and never rotates
identities. On a block it records a cooldown and refuses further calls until it
elapses. Use a SERP API provider for a supported path.
"""

from __future__ import annotations

import random
import time
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, ClassVar

from outreach.adapters.search.base import SearchPage, SearchProvider
from outreach.adapters.search.google_selectors import (
    CONSENT_BUTTON_SELECTORS,
    build_search_url,
    is_block_page,
    parse_results_html,
)
from outreach.config.settings import CustomGoogleSettings, SearchSettings
from outreach.core.clock import Clock, SystemClock
from outreach.core.errors import BlockedError
from outreach.core.registry import register

if TYPE_CHECKING:
    from playwright.sync_api import Browser, Playwright


@register("search", "custom_google")
class CustomGoogleSearch(SearchProvider):
    name: ClassVar[str] = "custom_google"
    cost_per_call_usd: float = 0.0

    def __init__(self, settings: SearchSettings, *, clock: Clock | None = None) -> None:
        self._config: CustomGoogleSettings = settings.custom_google
        self._country = settings.country
        self._language = settings.language
        self._clock = clock or SystemClock()
        self._blocked_until: datetime | None = None
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None

    def search(
        self,
        query: str,
        *,
        page: int = 1,
        num: int = 10,
        country: str | None = None,
        language: str | None = None,
    ) -> SearchPage:
        self._guard_cooldown()
        url = build_search_url(
            query,
            page=page,
            num=num,
            country=country or self._country,
            language=language or self._language,
        )
        html, final_url = self._render(url)
        if is_block_page(html, final_url):
            self._enter_cooldown()
            raise BlockedError(f"Google blocked the custom scraper for {query!r}.")
        return SearchPage(
            query=query,
            page=page,
            provider=self.name,
            results=parse_results_html(html),
            has_more=False,
        )

    def _guard_cooldown(self) -> None:
        if self._blocked_until is None:
            return
        if self._clock.now() < self._blocked_until:
            raise BlockedError(
                f"custom_google is in cooldown until {self._blocked_until.isoformat()}."
            )
        self._blocked_until = None

    def _enter_cooldown(self) -> None:
        self._blocked_until = self._clock.now() + timedelta(minutes=self._config.cooldown_minutes)

    def _render(self, url: str) -> tuple[str, str]:
        """Fetch the rendered page and its final URL. The only browser code."""
        time.sleep(random.uniform(self._config.min_delay_s, self._config.max_delay_s))
        browser = self._ensure_browser()
        page = browser.new_page()
        try:
            page.goto(url, wait_until="domcontentloaded")
            if self._config.accept_consent:
                _accept_consent(page)
            return page.content(), page.url
        finally:
            page.close()

    def _ensure_browser(self) -> Browser:
        if self._browser is not None:
            return self._browser
        from playwright.sync_api import sync_playwright

        self._playwright = sync_playwright().start()
        launch_args: dict[str, Any] = {"headless": self._config.headless}
        if self._config.proxy_url:
            launch_args["proxy"] = {"server": self._config.proxy_url}
        self._browser = self._playwright.chromium.launch(**launch_args)
        return self._browser

    def close(self) -> None:
        if self._browser is not None:
            self._browser.close()
            self._browser = None
        if self._playwright is not None:
            self._playwright.stop()
            self._playwright = None


def _accept_consent(page: object) -> None:
    for selector in CONSENT_BUTTON_SELECTORS:
        button = page.query_selector(selector)  # type: ignore[attr-defined]
        if button is not None:
            button.click()
            page.wait_for_load_state("domcontentloaded")  # type: ignore[attr-defined]
            return
