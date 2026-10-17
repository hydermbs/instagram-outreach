"""Two concurrent registrations of the same handle must yield one lead.

Needs a real MySQL (unique index + row locking); deselected by default.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from outreach.config.settings import get_settings
from outreach.db.models import Base, Campaign, Lead
from outreach.services.dedupe import register_candidates
from outreach.services.instagram_links import ParsedLink

pytestmark = pytest.mark.integration


@pytest.fixture
def sessions() -> Iterator[sessionmaker[Session]]:
    engine = create_engine(get_settings().db.sqlalchemy_url)
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, expire_on_commit=False)
    engine.dispose()


def test_parallel_registration_creates_single_lead(sessions: sessionmaker[Session]) -> None:
    with sessions() as setup:
        campaign = Campaign(
            name="race", niche="n", offer={}, tone="t", query_templates=[], criteria={},
            threshold=60, channels=["email"], language="en", active=True,
        )
        setup.add(campaign)
        setup.commit()
        campaign_id = campaign.id

    link = [ParsedLink(handle="racer", source_url="https://www.instagram.com/racer/")]
    with sessions() as a, sessions() as b:
        summary_a = register_candidates(a, campaign_id=campaign_id, run_id=1, links=link)
        summary_b = register_candidates(b, campaign_id=campaign_id, run_id=2, links=link)
        a.commit()
        b.commit()

    assert summary_a.new + summary_b.new == 1
    assert summary_a.duplicate + summary_b.duplicate == 1
    with sessions() as check:
        racers = list(check.scalars(select(Lead).where(Lead.handle == "racer")))
    assert len(racers) == 1
