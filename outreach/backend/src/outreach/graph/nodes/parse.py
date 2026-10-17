"""Node: extract candidate profile handles from search results."""

from __future__ import annotations

from collections.abc import Callable

from outreach.domain.search import SearchResult
from outreach.graph.state import Deps, RunState, merge_stats
from outreach.services.instagram_links import extract_profile_handles


def make_parse(deps: Deps) -> Callable[[RunState], RunState]:
    def node(state: RunState) -> RunState:
        # Coerce in case the checkpointer round-tripped results to plain dicts.
        results = [SearchResult.model_validate(result) for result in state["search_results"]]
        links = extract_profile_handles(results)
        return {"parsed_links": links, "stats": merge_stats(state, {"candidates": len(links)})}

    return node
