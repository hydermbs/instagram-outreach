from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from outreach.db.models import Base, Campaign, Lead
from outreach.db.repositories.leads import LeadRepository


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture
def campaign(session: Session) -> Campaign:
    campaign = Campaign(
        name="c",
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


def test_get_or_create_normalizes_and_is_idempotent(session: Session, campaign: Campaign) -> None:
    repo = LeadRepository(session)

    lead, created = repo.get_or_create_by_handle("@Foo", campaign_id=campaign.id)
    assert created is True
    assert lead.handle == "foo"

    again, created_again = repo.get_or_create_by_handle(
        "https://instagram.com/foo/", campaign_id=campaign.id
    )
    assert created_again is False
    assert again.id == lead.id


def test_unique_handle_is_enforced(session: Session, campaign: Campaign) -> None:
    session.add(Lead(handle="dup", campaign_id=campaign.id))
    session.flush()
    session.add(Lead(handle="dup", campaign_id=campaign.id))
    with pytest.raises(IntegrityError):
        session.flush()


def test_enum_persists_by_value_not_name(session: Session, campaign: Campaign) -> None:
    lead = Lead(handle="e", campaign_id=campaign.id)
    session.add(lead)
    session.flush()
    stored = session.execute(
        text("SELECT status FROM leads WHERE id = :id"), {"id": lead.id}
    ).scalar_one()
    assert stored == "discovered"  # the value, not "DISCOVERED"
