"""Integration tests against a real MySQL (docker compose). Marked `integration`."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text

from outreach.db.models import Campaign, Lead
from outreach.db.repositories.leads import LeadRepository
from outreach.db.session import get_engine, session_scope

pytestmark = pytest.mark.integration


@pytest.fixture
def migrated() -> Iterator[None]:
    config = Config("alembic.ini")
    command.upgrade(config, "head")
    yield
    command.downgrade(config, "base")


def test_schema_uses_utf8mb4() -> None:
    config = Config("alembic.ini")
    command.upgrade(config, "head")
    try:
        with get_engine().connect() as connection:
            charset = connection.execute(
                text(
                    "SELECT ccsa.character_set_name "
                    "FROM information_schema.tables t "
                    "JOIN information_schema.collation_character_set_applicability ccsa "
                    "ON ccsa.collation_name = t.table_collation "
                    "WHERE t.table_name = 'leads'"
                )
            ).scalar_one()
        assert charset == "utf8mb4"
    finally:
        command.downgrade(config, "base")


def test_unique_handle_and_get_or_create(migrated: None) -> None:
    with session_scope() as session:
        campaign = Campaign(
            name="integration",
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
        campaign_id = campaign.id

    with session_scope() as session:
        repo = LeadRepository(session)
        first, created = repo.get_or_create_by_handle("@Dup", campaign_id=campaign_id)
        assert created is True
        second, created_again = repo.get_or_create_by_handle(
            "https://instagram.com/dup", campaign_id=campaign_id
        )
        assert created_again is False
        assert second.id == first.id

    with session_scope() as session:
        assert len(session.query(Lead).all()) == 1
