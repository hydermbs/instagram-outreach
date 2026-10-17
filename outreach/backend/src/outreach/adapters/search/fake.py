"""Deterministic in-memory search provider for tests."""

from __future__ import annotations

from typing import ClassVar

from outreach.adapters.search.base import SearchPage, SearchProvider


class FakeSearchProvider(SearchProvider):
    """Replays canned pages per query; can raise a chosen error on the Nth call.

    ``pages`` maps a query to its pages in order (index 0 is page 1). ``errors``
    maps a 1-based call number to the error to raise on that call, so fallback
    and retry behaviour can be exercised deterministically.
    """

    name: ClassVar[str] = "fake"

    def __init__(
        self,
        pages: dict[str, list[SearchPage]] | None = None,
        *,
        errors: dict[int, Exception] | None = None,
        cost_per_call_usd: float = 0.0,
        name: str = "fake",
    ) -> None:
        self._pages = pages or {}
        self._errors = errors or {}
        self.cost_per_call_usd = cost_per_call_usd
        self._name = name
        self.calls = 0

    def search(
        self,
        query: str,
        *,
        page: int = 1,
        num: int = 10,
        country: str | None = None,
        language: str | None = None,
    ) -> SearchPage:
        self.calls += 1
        error = self._errors.get(self.calls)
        if error is not None:
            raise error
        pages = self._pages.get(query, [])
        if 1 <= page <= len(pages):
            return pages[page - 1].model_copy(update={"provider": self._name})
        return SearchPage(query=query, page=page, provider=self._name, results=[], has_more=False)
