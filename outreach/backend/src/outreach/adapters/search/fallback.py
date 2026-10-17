"""Try each search provider in order, falling through on provider failures."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import ClassVar

from outreach.adapters.search.base import SearchPage, SearchProvider
from outreach.core.errors import (
    BlockedError,
    BudgetExceededError,
    ConfigError,
    ProviderError,
    RateLimitedError,
)
from outreach.services.costs import SearchBudget

logger = logging.getLogger(__name__)

# Errors that mean "this provider can't serve the call, try the next one".
_FALL_THROUGH = (RateLimitedError, BlockedError, ProviderError)


@dataclass
class _Attempt:
    """Accumulated outcome while walking the provider chain for one query."""

    failures: list[str]
    budget_blocked: bool = False


class FallbackSearchProvider(SearchProvider):
    name: ClassVar[str] = "fallback"

    def __init__(
        self, providers: list[SearchProvider], *, budget: SearchBudget | None = None
    ) -> None:
        if not providers:
            raise ConfigError("FallbackSearchProvider needs at least one provider.")
        self._providers = providers
        self._budget = budget
        self._config_warned: set[str] = set()

    @property
    def spent_usd(self) -> float:
        return self._budget.spent_usd if self._budget is not None else 0.0

    def search(
        self,
        query: str,
        *,
        page: int = 1,
        num: int = 10,
        country: str | None = None,
        language: str | None = None,
    ) -> SearchPage:
        attempt = _Attempt(failures=[])
        for provider in self._providers:
            result = self._try_provider(
                provider, query, page=page, num=num, country=country, language=language,
                attempt=attempt,
            )
            if result is not None:
                return result
        if attempt.budget_blocked:
            raise BudgetExceededError(f"Search budget exhausted before serving {query!r}.")
        raise ProviderError(
            f"All search providers failed for {query!r}: {'; '.join(attempt.failures)}"
        )

    def _try_provider(
        self,
        provider: SearchProvider,
        query: str,
        *,
        page: int,
        num: int,
        country: str | None,
        language: str | None,
        attempt: _Attempt,
    ) -> SearchPage | None:
        if self._budget is not None:
            try:
                self._budget.check(provider.cost_per_call_usd)
            except BudgetExceededError:
                attempt.budget_blocked = True
                attempt.failures.append(f"{provider.name}: budget")
                return None
        try:
            result = provider.search(
                query, page=page, num=num, country=country, language=language
            )
        except ConfigError as error:
            self._warn_config_once(provider.name, error)
            attempt.failures.append(f"{provider.name}: config")
            return None
        except _FALL_THROUGH as error:
            self._record(provider)
            attempt.failures.append(f"{provider.name}: {type(error).__name__}")
            return None
        self._record(provider)
        return result

    def _record(self, provider: SearchProvider) -> None:
        if self._budget is not None:
            self._budget.record(provider.cost_per_call_usd)

    def _warn_config_once(self, provider_name: str, error: ConfigError) -> None:
        if provider_name in self._config_warned:
            return
        self._config_warned.add(provider_name)
        logger.warning("search provider %s misconfigured: %s", provider_name, error)

    def close(self) -> None:
        for provider in self._providers:
            provider.close()
