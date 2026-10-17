"""Assemble the discovery graph: generate_queries -> search -> parse -> dedupe."""

from __future__ import annotations

from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph

from outreach.graph.nodes.dedupe import make_dedupe
from outreach.graph.nodes.generate_queries import make_generate_queries
from outreach.graph.nodes.parse import make_parse
from outreach.graph.nodes.search import make_search
from outreach.graph.state import Deps, RunState


def build_graph(deps: Deps, *, checkpointer: BaseCheckpointSaver[Any] | None = None) -> Any:
    # langgraph is treated as an untyped dependency; keep its generics off mypy.
    builder: Any = StateGraph(RunState)
    builder.add_node("generate_queries", make_generate_queries(deps))
    builder.add_node("search", make_search(deps))
    builder.add_node("parse", make_parse(deps))
    builder.add_node("dedupe", make_dedupe(deps))

    builder.add_edge(START, "generate_queries")
    builder.add_edge("generate_queries", "search")
    builder.add_edge("search", "parse")
    builder.add_edge("parse", "dedupe")
    builder.add_edge("dedupe", END)

    return builder.compile(checkpointer=checkpointer)
