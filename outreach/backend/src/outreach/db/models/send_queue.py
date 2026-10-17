from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from outreach.db.base import Base, IntPk, TimestampMixin, fk_column_type


class SendQueueItem(TimestampMixin, Base):
    __tablename__ = "send_queue"

    id: Mapped[IntPk]
    message_id: Mapped[int] = mapped_column(
        fk_column_type(), ForeignKey("messages.id"), unique=True
    )
    not_before: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    state: Mapped[str] = mapped_column(String(16), default="queued")
