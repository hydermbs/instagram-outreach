from __future__ import annotations

import pytest

from outreach.adapters.search.custom_google import CustomGoogleSearch
from outreach.adapters.search.factory import build_search
from outreach.adapters.search.fake import FakeSearchProvider
from outreach.adapters.search.fallback import FallbackSearchProvider
from outreach.adapters.search.serper import SerperSearch
from outreach.config.settings import Settings
from outreach.core.errors import (
    BlockedError,
    BudgetExceededError,
    ConfigError,
    ProviderError,
    RateLimitedError,
)
from outreach.domain.search import SearchPage, SearchResult
from outreach.services.costs import SearchBudget


def _page(query: str, provider: str) -> SearchPage:
    return SearchPage(
        query=query,
        page=1,
        provider=provider,
        results=[SearchResult(title="t", url="https://www.instagram.com/x/")],
    )


def _provider(name: str, **kwargs: object) -> FakeSearchProvider:
    return FakeSearchProvider(pages={"q": [_page("q", name)]}, name=name, **kwargs)  # type: ignore[arg-type]


def test_falls_through_rate_limited_to_next_provider() -> None:
    first = _provider("a", errors={1: RateLimitedError("429")})
    second = _provider("b")
    chain = FallbackSearchProvider([first, second])

    page = chain.search("q")

    assert page.provider == "b"  # attribution records the serving provider
    assert first.calls == 1
    assert second.calls == 1


@pytest.mark.parametrize("error", [RateLimitedError(""), BlockedError(""), ProviderError("")])
def test_each_failure_class_falls_through(error: Exception) -> None:
    first = _provider("a", errors={1: error})
    chain = FallbackSearchProvider([first, _provider("b")])
    assert chain.search("q").provider == "b"


def test_config_error_falls_through_and_warns_once(caplog: pytest.LogCaptureFixture) -> None:
    first = _provider("a", errors={1: ConfigError("missing key"), 2: ConfigError("missing key")})
    chain = FallbackSearchProvider([first, _provider("b")])

    with caplog.at_level("WARNING"):
        chain.search("q")
        chain.search("q")  # first provider still misconfigured

    warnings = [r for r in caplog.records if "misconfigured" in r.getMessage()]
    assert len(warnings) == 1  # warned once per provider per run


def test_all_failures_raise_provider_error() -> None:
    a = _provider("a", errors={1: ProviderError("")})
    b = _provider("b", errors={1: BlockedError("")})
    with pytest.raises(ProviderError):
        FallbackSearchProvider([a, b]).search("q")


def test_budget_stops_before_exceeding_cap() -> None:
    budget = SearchBudget(max_spend_usd=0.005)
    paid = _provider("paid", cost_per_call_usd=0.003)
    chain = FallbackSearchProvider([paid], budget=budget)

    chain.search("q")  # 0.003 spent
    with pytest.raises(BudgetExceededError):
        chain.search("q")  # 0.006 would exceed 0.005
    assert paid.calls == 1  # the second paid call never happened
    assert budget.spent_usd == pytest.approx(0.003)


def test_budget_skips_paid_but_serves_free_fallback() -> None:
    budget = SearchBudget(max_spend_usd=0.0)
    paid = _provider("paid", cost_per_call_usd=0.003)
    free = _provider("free", cost_per_call_usd=0.0)
    chain = FallbackSearchProvider([paid, free], budget=budget)

    page = chain.search("q")

    assert page.provider == "free"
    assert paid.calls == 0  # skipped on budget, not called


def test_build_search_wraps_single_provider() -> None:
    settings = Settings(search={"providers": "custom_google"})
    chain = build_search(settings)
    assert isinstance(chain, FallbackSearchProvider)
    assert len(chain._providers) == 1
    assert isinstance(chain._providers[0], CustomGoogleSearch)


def test_build_search_orders_the_chain() -> None:
    settings = Settings(search={"providers": "serper,custom_google", "serper_api_key": "k"})
    chain = build_search(settings)
    assert isinstance(chain._providers[0], SerperSearch)
    assert isinstance(chain._providers[1], CustomGoogleSearch)
    chain.close()
