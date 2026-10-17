from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from outreach.db.models.campaign import Campaign


class CampaignRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, campaign_id: int) -> Campaign | None:
        return self.session.get(Campaign, campaign_id)

    def get_by_name(self, name: str) -> Campaign | None:
        return self.session.scalars(select(Campaign).where(Campaign.name == name)).one_or_none()

    def create(self, **fields: Any) -> Campaign:
        campaign = Campaign(**fields)
        self.session.add(campaign)
        self.session.flush()
        return campaign

    def upsert_by_name(self, name: str, **fields: Any) -> tuple[Campaign, bool]:
        """Create a campaign or update the existing one with the same name."""
        existing = self.get_by_name(name)
        if existing is None:
            return self.create(name=name, **fields), True
        for key, value in fields.items():
            setattr(existing, key, value)
        self.session.flush()
        return existing, False

    def set_active(self, campaign_id: int, active: bool) -> Campaign | None:
        campaign = self.get(campaign_id)
        if campaign is None:
            return None
        campaign.active = active
        return campaign

    def list_active(self) -> list[Campaign]:
        return list(self.session.scalars(select(Campaign).where(Campaign.active.is_(True))))
