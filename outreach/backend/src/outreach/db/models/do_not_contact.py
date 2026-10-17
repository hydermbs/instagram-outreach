from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from outreach.db.base import Base, IntPk, utc_now_naive


class DoNotContact(Base):
    __tablename__ = "do_not_contact"
    __table_args__ = (UniqueConstraint("kind", "value", name="uq_do_not_contact_kind_value"),)

    id: Mapped[IntPk]
    kind: Mapped[str] = mapped_column(String(16))  # email / handle / domain
    value: Mapped[str] = mapped_column(String(255))
    reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now_naive)
