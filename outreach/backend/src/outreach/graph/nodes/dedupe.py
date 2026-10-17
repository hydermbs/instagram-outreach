"""Node: register candidate handles as leads and write discovered events."""

from __future__ import annotations

from collections.abc import Callable

from outreach.core.errors import ConfigError
from outreach.db.repositories.runs import RunRepository
from outreach.graph.state import Deps, RunState, merge_stats
from outreach.services.dedupe import register_candidates
from outreach.services.instagram_links import ParsedLink


def make_dedupe(deps: Deps) -> Callable[[RunState], RunState]:
    def node(state: RunState) -> RunState:
        links = [ParsedLink.model_validate(link) for link in state["parsed_links"]]
        limit = state.get("limit")
        if limit is not None:
            links = links[:limit]
        run_id = state["run_id"]
        with deps.session() as session:
            run = RunRepository(session).get(run_id)
            if run is None:
                raise ConfigError(f"Run {run_id} does not exist.")
            summary = register_candidates(
                session, campaign_id=run.campaign_id, run_id=run_id, links=links
            )
        stats = merge_stats(
            state,
            {
                "new": summary.new,
                "duplicate": summary.duplicate,
                "dnc": summary.dnc,
                "total_seen": summary.total_seen,
            },
        )
        return {"candidate_handles": summary.new_handles, "stats": stats}

    return node
