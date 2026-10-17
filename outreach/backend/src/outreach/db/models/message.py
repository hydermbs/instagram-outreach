from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from outreach.core.enums import Channel
from outreach.db.base import Base, IntPk, TimestampMixin, enum_column, fk_column_type


class Message(TimestampMixin, Base):
    __tablename__ = "messages"
    __table_args__ = (
        UniqueConstraint("lead_id", "sequence_no", name="uq_messages_lead_id_sequence_no"),
    )

    id: Mapped[IntPk]
    lead_id: Mapped[int] = mapped_column(fk_column_type(), ForeignKey("leads.id"))
    sequence_no: Mapped[int] = mapped_column(Integer, default=1)
    channel: Mapped[Channel] = mapped_column(enum_column(Channel))
    subject: Mapped[str | None] = mapped_column(String(255), nullable=True)
    body: Mapped[str] = mapped_column(Text)
    facts_used: Mapped[list[Any]] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(32), default="draft")
    approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(128), unique=True)
