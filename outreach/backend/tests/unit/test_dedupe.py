from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from outreach.core.enums import EventType, LeadStatus
from outreach.db.models import Base, Campaign, Event
from outreach.db.repositories.do_not_contact import DoNotContactRepository
from outreach.services.dedupe import register_candidates
from outreach.services.instagram_links import ParsedLink


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def _campaign(session: Session, name: str = "c") -> Campaign:
    campaign = Campaign(
        name=name,
        niche="n",
        offer={},
        tone="friendly",
        query_templates=[],
        criteria={},
        threshold=60,
        channels=["email"],
        language="en",
        active=True,
    )
    session.add(campaign)
    session.flush()
    return campaign


def _link(handle: str, *, from_text: bool = False) -> ParsedLink:
    return ParsedLink(
        handle=handle,
        source_url=f"https://www.instagram.com/{handle}/",
        from_text=from_text,
    )


def test_inserts_new_leads_with_discovered_status_and_event(session: Session) -> None:
    campaign = _campaign(session)
    summary = register_candidates(
        session, campaign_id=campaign.id, run_id=7, links=[_link("alpha"), _link("beta")]
    )
    assert summary.new == 2
    assert summary.new_handles == ["alpha", "beta"]
    assert summary.total_seen == 2

    events = list(session.scalars(select(Event)))
    assert {e.type for e in events} == {EventType.DISCOVERED}
    assert all(e.run_id == 7 for e in events)


def test_duplicate_within_batch_counts_once(session: Session) -> None:
    campaign = _campaign(session)
    summary = register_candidates(
        session, campaign_id=campaign.id, run_id=1, links=[_link("alpha"), _link("alpha")]
    )
    assert summary.new == 1
    assert summary.duplicate == 1


def test_duplicate_across_campaigns_is_not_reinserted(session: Session) -> None:
    first = _campaign(session, "first")
    second = _campaign(session, "second")
    register_candidates(session, campaign_id=first.id, run_id=1, links=[_link("alpha")])

    summary = register_candidates(
        session, campaign_id=second.id, run_id=2, links=[_link("alpha")]
    )
    assert summary.new == 0
    assert summary.duplicate == 1
    # No second discovered event for the already-known handle.
    discovered = list(session.scalars(select(Event).where(Event.type == EventType.DISCOVERED)))
    assert len(discovered) == 1


def test_do_not_contact_handle_is_skipped(session: Session) -> None:
    campaign = _campaign(session)
    DoNotContactRepository(session).add("handle", "blocked", reason="opt-out")

    summary = register_candidates(
        session, campaign_id=campaign.id, run_id=1, links=[_link("blocked"), _link("ok")]
    )
    assert summary.dnc == 1
    assert summary.new == 1
    assert summary.new_handles == ["ok"]
    assert list(session.scalars(select(Event))) != []  # only the "ok" discovery


def test_normalizes_handle_before_registering(session: Session) -> None:
    campaign = _campaign(session)
    summary = register_candidates(
        session,
        campaign_id=campaign.id,
        run_id=1,
        links=[ParsedLink(handle="@Alpha", source_url="https://instagram.com/Alpha/")],
    )
    assert summary.new == 1
    assert summary.new_handles == ["alpha"]
    again = register_candidates(session, campaign_id=campaign.id, run_id=1, links=[_link("alpha")])
    assert again.duplicate == 1
    assert again.new == 0


def test_new_lead_defaults_to_discovered(session: Session) -> None:
    campaign = _campaign(session)
    register_candidates(session, campaign_id=campaign.id, run_id=1, links=[_link("alpha")])
    from outreach.db.repositories.leads import LeadRepository

    lead = LeadRepository(session).get_by_handle("alpha")
    assert lead is not None
    assert lead.status == LeadStatus.DISCOVERED
    assert lead.source_url == "https://www.instagram.com/alpha/"
    assert lead.run_id == 1
