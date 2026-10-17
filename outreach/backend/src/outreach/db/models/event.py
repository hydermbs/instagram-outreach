from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from outreach.core.enums import EventType
from outreach.db.base import Base, IntPk, enum_column, fk_column_type, utc_now_naive


class Event(Base):
    """Append-only audit log. No updated_at; rows are never mutated."""

    __tablename__ = "events"
    __table_args__ = (Index("ix_events_lead_id_at", "lead_id", "at"),)

    id: Mapped[IntPk]
    lead_id: Mapped[int | None] = mapped_column(
        fk_column_type(), ForeignKey("leads.id"), nullable=True
    )
    run_id: Mapped[int | None] = mapped_column(
        fk_column_type(), ForeignKey("runs.id"), nullable=True
    )
    type: Mapped[EventType] = mapped_column(enum_column(EventType))
    at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive)
    meta: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
