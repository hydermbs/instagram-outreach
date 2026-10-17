"""SerpAPI (serpapi.com) JSON Search API."""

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

_ENDPOINT = "https://serpapi.com/search.json"


@register("search", "serpapi")
class SerpApiSearch(SearchProvider):
    name: ClassVar[str] = "serpapi"

    def __init__(self, settings: SearchSettings) -> None:
        if not settings.serpapi_api_key:
            raise ConfigError("SEARCH__SERPAPI_API_KEY is required for the serpapi provider.")
        self.cost_per_call_usd = settings.cost_per_call_usd
        self._api_key = settings.serpapi_api_key.get_secret_value()
        self._country = settings.country
        self._language = settings.language
        self._client = httpx.Client(timeout=DEFAULT_TIMEOUT_S)

    def search(
        self,
        query: str,
        *,
        page: int = 1,
        num: int = 10,
        country: str | None = None,
        language: str | None = None,
    ) -> SearchPage:
        params = {
            "engine": "google",
            "q": query,
            "num": num,
            "start": (page - 1) * num,
            "gl": country or self._country,
            "hl": language or self._language,
            "api_key": self._api_key,
        }
        fetch = with_retries(self._fetch)
        body = fetch(params)
        results = results_from_organic(body.get("organic_results", []))
        return SearchPage(
            query=query,
            page=page,
            provider=self.name,
            results=results,
            has_more=len(results) >= num,
        )

    def _fetch(self, params: dict[str, Any]) -> dict[str, Any]:
        response = self._client.get(_ENDPOINT, params=params)
        raise_for_search_status(response, provider=self.name)
        data: dict[str, Any] = response.json()
        return data

    def close(self) -> None:
        self._client.close()
