"""Node: fetch pages for every query, stopping on budget."""

from __future__ import annotations

import logging
from collections.abc import Callable

from outreach.core.errors import BudgetExceededError, ProviderError
from outreach.domain.search import SearchResult
from outreach.graph.state import Deps, RunState, merge_stats

logger = logging.getLogger(__name__)


def make_search(deps: Deps) -> Callable[[RunState], RunState]:
    search_settings = deps.settings.search

    def node(state: RunState) -> RunState:
        results: list[SearchResult] = []
        pages_fetched = 0
        budget_hit = False
        for query in state["queries"]:
            fetched, blocked = _fetch_query(deps, query, results)
            pages_fetched += fetched
            if blocked:
                budget_hit = True
                break
        stats = merge_stats(
            state,
            {"pages_fetched": pages_fetched, "results": len(results), "budget_hit": budget_hit},
        )
        return {"search_results": results, "pages_fetched": pages_fetched, "stats": stats}

    def _fetch_query(deps: Deps, query: str, results: list[SearchResult]) -> tuple[int, bool]:
        fetched = 0
        for page in range(1, search_settings.max_pages + 1):
            try:
                search_page = deps.search.search(
                    query,
                    page=page,
                    num=search_settings.results_per_page,
                    country=search_settings.country,
                    language=search_settings.language,
                )
            except BudgetExceededError:
                return fetched, True
            except ProviderError as error:
                logger.warning("search failed for %r: %s", query, error)
                return fetched, False
            fetched += 1
            results.extend(search_page.results)
            if not search_page.has_more:
                break
        return fetched, False

    return node
