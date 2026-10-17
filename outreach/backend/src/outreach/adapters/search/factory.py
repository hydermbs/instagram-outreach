"""Build the configured search provider chain.

Importing the implementation modules runs their ``@register`` decorators.
Always returns a ``FallbackSearchProvider`` (even for one provider) so the
per-run spend budget is enforced in a single place.
"""

from __future__ import annotations

from outreach.adapters.search import custom_google, serpapi, serper  # noqa: F401
from outreach.adapters.search.base import SearchProvider
from outreach.adapters.search.fallback import FallbackSearchProvider
from outreach.config.settings import Settings
from outreach.core.registry import get
from outreach.services.costs import SearchBudget


def build_search(settings: Settings) -> FallbackSearchProvider:
    providers = [_build_one(name, settings) for name in settings.search.providers]
    budget = SearchBudget(settings.search.max_spend_usd_per_run)
    return FallbackSearchProvider(providers, budget=budget)


def _build_one(name: str, settings: Settings) -> SearchProvider:
    implementation = get("search", name)
    provider = implementation(settings.search)
    assert isinstance(provider, SearchProvider)
    return provider
