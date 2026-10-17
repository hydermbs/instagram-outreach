"""Graph state and the dependency bundle nodes receive via closure."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import Any, TypedDict

from sqlalchemy.orm import Session

from outreach.adapters.llm.base import LLMClient
from outreach.adapters.search.base import SearchProvider
from outreach.config.settings import Settings
from outreach.domain.campaign import CampaignConfig
from outreach.domain.search import SearchResult
from outreach.services.instagram_links import ParsedLink

SessionFactory = Callable[[], AbstractContextManager[Session]]


class RunState(TypedDict, total=False):
    campaign: CampaignConfig
    run_id: int
    limit: int | None
    queries: list[str]
    search_results: list[SearchResult]
    parsed_links: list[ParsedLink]
    pages_fetched: int
    candidate_handles: list[str]
    stats: dict[str, Any]


@dataclass
class Deps:
    """Everything the nodes need, injected so tests can supply fakes."""

    settings: Settings
    session_factory: SessionFactory
    search: SearchProvider
    llm: LLMClient | None = None

    def session(self) -> AbstractContextManager[Session]:
        return self.session_factory()


def merge_stats(state: RunState, updates: dict[str, Any]) -> dict[str, Any]:
    return {**state.get("stats", {}), **updates}
