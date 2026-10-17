"""Serper.dev JSON Search API."""

from __future__ import annotations

from typing import Any, ClassVar

import httpx

from outreach.adapters.search.base import (
    DEFAULT_TIMEOUT_S,
    SearchPage,
    SearchProvider,
    raise_for_search_status,
    results_from_organic,
)
from outreach.config.settings import SearchSettings
from outreach.core.errors import ConfigError
from outreach.core.registry import register
from outreach.core.retry import with_retries

_ENDPOINT = "https://google.serper.dev/search"


@register("search", "serper")
class SerperSearch(SearchProvider):
    name: ClassVar[str] = "serper"

    def __init__(self, settings: SearchSettings) -> None:
        if not settings.serper_api_key:
            raise ConfigError("SEARCH__SERPER_API_KEY is required for the serper provider.")
        self.cost_per_call_usd = settings.cost_per_call_usd
        self._country = settings.country
        self._language = settings.language
        self._client = httpx.Client(
            timeout=DEFAULT_TIMEOUT_S,
            headers={
                "X-API-KEY": settings.serper_api_key.get_secret_value(),
                "Content-Type": "application/json",
            },
        )

    def search(
        self,
        query: str,
        *,
        page: int = 1,
        num: int = 10,
        country: str | None = None,
        language: str | None = None,
    ) -> SearchPage:
        payload = {
            "q": query,
            "num": num,
            "page": page,
            "gl": country or self._country,
            "hl": language or self._language,
        }
        fetch = with_retries(self._fetch)
        body = fetch(payload)
        results = results_from_organic(body.get("organic", []))
        return SearchPage(
            query=query,
            page=page,
            provider=self.name,
            results=results,
            has_more=len(results) >= num,
        )

    def _fetch(self, payload: dict[str, Any]) -> dict[str, Any]:
        response = self._client.post(_ENDPOINT, json=payload)
        raise_for_search_status(response, provider=self.name)
        data: dict[str, Any] = response.json()
        return data

    def close(self) -> None:
        self._client.close()
