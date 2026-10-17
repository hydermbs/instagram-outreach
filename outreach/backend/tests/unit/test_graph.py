from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from langgraph.checkpoint.memory import MemorySaver
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

import outreach.graph.nodes.dedupe as dedupe_node
from outreach.adapters.search.fake import FakeSearchProvider
from outreach.config.settings import Settings
from outreach.db.models import Base, Campaign, Lead, Run
from outreach.domain.campaign import CampaignConfig, OfferConfig
from outreach.domain.search import SearchPage, SearchResult
from outreach.graph.builder import build_graph
from outreach.graph.state import Deps

PROMPTS_DIR = Path(__file__).parents[3] / "prompts"


@pytest.fixture
def sessions() -> Iterator[sessionmaker[Session]]:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, expire_on_commit=False)
    engine.dispose()


def _seed_campaign_and_run(factory: sessionmaker[Session]) -> int:
    with factory() as session:
        campaign = Campaign(
            name="c", niche="yoga", region="Portland", offer={}, tone="t",
            query_templates=["site:instagram.com yoga"], criteria={}, threshold=60,
            channels=["email"], language="en", active=True,
        )
        session.add(campaign)
        session.flush()
        run = Run(campaign_id=campaign.id, status="running", dry_run=False, stats={})
        session.add(run)
        session.flush()
        session.commit()
        return run.id


def _campaign_config() -> CampaignConfig:
    return CampaignConfig(
        name="c", niche="yoga", region="Portland", offer=OfferConfig(service="x"),
        query_templates=["site:instagram.com yoga"],
    )


def _fake_search() -> FakeSearchProvider:
    page = SearchPage(
        query="site:instagram.com yoga",
        page=1,
        results=[
            SearchResult(title="a", url="https://www.instagram.com/jane.yoga/"),
            SearchResult(title="b", url="https://www.instagram.com/portland.flow/"),
            SearchResult(title="c", url="https://www.instagram.com/p/Cnoowner/"),
        ],
    )
    return FakeSearchProvider({"site:instagram.com yoga": [page]})


def _deps(factory: sessionmaker[Session], search: FakeSearchProvider) -> Deps:
    from contextlib import contextmanager

    @contextmanager
    def scope() -> Iterator[Session]:
        session = factory()
        try:
            yield session
            session.commit()
        finally:
            session.close()

    settings = Settings(prompts_dir=str(PROMPTS_DIR), search={"max_pages": 1})
    return Deps(settings=settings, session_factory=scope, search=search, llm=None)


def test_graph_creates_leads_and_is_idempotent(sessions: sessionmaker[Session]) -> None:
    run_id = _seed_campaign_and_run(sessions)
    search = _fake_search()
    deps = _deps(sessions, search)
    graph = build_graph(deps, checkpointer=MemorySaver())
    thread = {"configurable": {"thread_id": f"run-{run_id}"}}

    result = graph.invoke({"campaign": _campaign_config(), "run_id": run_id, "limit": None}, thread)

    assert result["stats"]["new"] == 2
    assert sorted(result["candidate_handles"]) == ["jane.yoga", "portland.flow"]
    with sessions() as session:
        leads = list(session.scalars(select(Lead)))
    assert {lead.handle for lead in leads} == {"jane.yoga", "portland.flow"}

    # A second run over the same results adds no new leads.
    second = graph.invoke(
        {"campaign": _campaign_config(), "run_id": run_id, "limit": None},
        {"configurable": {"thread_id": f"run-{run_id}-again"}},
    )
    assert second["stats"]["new"] == 0
    assert second["stats"]["duplicate"] == 2


def test_kill_in_dedupe_then_resume_does_not_research(
    sessions: sessionmaker[Session], monkeypatch: pytest.MonkeyPatch
) -> None:
    run_id = _seed_campaign_and_run(sessions)
    search = _fake_search()
    deps = _deps(sessions, search)
    graph = build_graph(deps, checkpointer=MemorySaver())
    thread = {"configurable": {"thread_id": f"run-{run_id}"}}

    real_register = dedupe_node.register_candidates
    calls = {"n": 0}

    def flaky(*args: object, **kwargs: object) -> object:
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("boom in dedupe")
        return real_register(*args, **kwargs)

    monkeypatch.setattr(dedupe_node, "register_candidates", flaky)

    with pytest.raises(RuntimeError, match="boom in dedupe"):
        graph.invoke({"campaign": _campaign_config(), "run_id": run_id, "limit": None}, thread)

    searches_after_crash = search.calls
    assert searches_after_crash == 1  # one query, one page

    result = graph.invoke(None, thread)  # resume

    assert result["stats"]["new"] == 2
    assert search.calls == searches_after_crash  # search node was not re-run
    with sessions() as session:
        assert len(list(session.scalars(select(Lead)))) == 2
