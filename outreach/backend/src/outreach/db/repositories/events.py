from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from outreach.core.enums import EventType
from outreach.db.models.event import Event


class EventRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def append(
        self,
        event_type: EventType,
        *,
        lead_id: int | None = None,
        run_id: int | None = None,
        meta: dict[str, Any] | None = None,
    ) -> Event:
        event = Event(type=event_type, lead_id=lead_id, run_id=run_id, meta=meta or {})
        self.session.add(event)
        self.session.flush()
        return event

    def list_by_lead(self, lead_id: int) -> list[Event]:
        stmt = select(Event).where(Event.lead_id == lead_id).order_by(Event.at)
        return list(self.session.scalars(stmt))
