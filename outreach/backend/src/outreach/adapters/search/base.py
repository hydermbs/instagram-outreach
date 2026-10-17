"""Search adapter interface shared by every provider.

``SearchResult`` and ``SearchPage`` live in ``domain.search`` so that services
depend on the domain, not on an adapter.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, ClassVar

import httpx

from outreach.core.errors import ProviderError, RateLimitedError
from outreach.domain.search import SearchPage, SearchResult

__all__ = [
    "SearchPage",
    "SearchProvider",
    "SearchResult",
    "raise_for_search_status",
    "results_from_organic",
]

# No per-provider timeout key exists; a single conservative default is fine.
DEFAULT_TIMEOUT_S = 20.0


class SearchProvider(ABC):
    name: ClassVar[str]
    cost_per_call_usd: float = 0.0

    @abstractmethod
    def search(
        self,
        query: str,
        *,
        page: int = 1,
        num: int = 10,
        country: str | None = None,
        language: str | None = None,
    ) -> SearchPage: ...

    @property
    def spent_usd(self) -> float:
        """USD spent so far; only the budget-aware chain tracks real spend."""
        return 0.0

    def close(self) -> None:
        return None

    def __enter__(self) -> SearchProvider:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


def raise_for_search_status(response: httpx.Response, *, provider: str) -> None:
    """Translate an HTTP error into the project's typed errors.

    429 and 5xx are transient (``RateLimitedError``, retried by ``with_retries``);
    auth and other 4xx are permanent (``ProviderError``).
    """
    if response.is_success:
        return
    status = response.status_code
    detail = f"{provider} returned HTTP {status}"
    if status == 429 or status >= 500:
        raise RateLimitedError(detail)
    raise ProviderError(detail)


def results_from_organic(items: list[dict[str, Any]]) -> list[SearchResult]:
    """Map Google-style organic result dicts (title/link/snippet/position)."""
    return [
        SearchResult(
            title=item.get("title", ""),
            url=item.get("link", ""),
            snippet=item.get("snippet"),
            position=item.get("position", index + 1),
        )
        for index, item in enumerate(items)
        if item.get("link")
    ]
