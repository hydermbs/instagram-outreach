from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from outreach.core.enums import LeadStatus, RejectReason
from outreach.db.models.lead import Lead
from outreach.domain.lead import normalize_handle


class LeadRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, lead_id: int) -> Lead | None:
        return self.session.get(Lead, lead_id)

    def get_by_handle(self, handle: str) -> Lead | None:
        stmt = select(Lead).where(Lead.handle == normalize_handle(handle))
        return self.session.scalars(stmt).one_or_none()

    def get_or_create_by_handle(
        self,
        handle: str,
        *,
        campaign_id: int,
        defaults: dict[str, Any] | None = None,
    ) -> tuple[Lead, bool]:
        """Return (lead, created). Race-safe against a concurrent insert."""
        normalized = normalize_handle(handle)
        existing = self.get_by_handle(normalized)
        if existing is not None:
            return existing, False

        lead = Lead(handle=normalized, campaign_id=campaign_id, **(defaults or {}))
        try:
            with self.session.begin_nested():
                self.session.add(lead)
                self.session.flush()
        except IntegrityError:
            winner = self.get_by_handle(normalized)
            if winner is None:
                raise
            return winner, False
        return lead, True

    def update_status(
        self,
        lead_id: int,
        status: LeadStatus,
        *,
        reject_reason: RejectReason | None = None,
    ) -> Lead | None:
        lead = self.get(lead_id)
        if lead is None:
            return None
        lead.status = status
        lead.reject_reason = reject_reason
        return lead

    def list_by_campaign_status(
        self, campaign_id: int, status: LeadStatus | None = None
    ) -> list[Lead]:
        stmt = select(Lead).where(Lead.campaign_id == campaign_id)
        if status is not None:
            stmt = stmt.where(Lead.status == status)
        return list(self.session.scalars(stmt))
