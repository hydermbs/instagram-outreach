"""Node: turn the campaign into a query list."""

from __future__ import annotations

from collections.abc import Callable

from outreach.graph.state import Deps, RunState, merge_stats
from outreach.services.queries import generate_queries


def make_generate_queries(deps: Deps) -> Callable[[RunState], RunState]:
    def node(state: RunState) -> RunState:
        queries = generate_queries(
            state["campaign"], llm=deps.llm, prompts_dir=deps.settings.prompts_dir
        )
        return {"queries": queries, "stats": merge_stats(state, {"queries": len(queries)})}

    return node
