from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from outreach.core.enums import LeadStatus, RejectReason
from outreach.db.base import Base, IntPk, TimestampMixin, enum_column, fk_column_type


class Lead(TimestampMixin, Base):
    __tablename__ = "leads"
    __table_args__ = (
        Index("ix_leads_campaign_id_status", "campaign_id", "status"),
        Index("ix_leads_email", "email"),
    )

    id: Mapped[IntPk]
    campaign_id: Mapped[int] = mapped_column(fk_column_type(), ForeignKey("campaigns.id"))
    run_id: Mapped[int | None] = mapped_column(
        fk_column_type(), ForeignKey("runs.id"), nullable=True
    )
    handle: Mapped[str] = mapped_column(String(64), unique=True)
    source_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    status: Mapped[LeadStatus] = mapped_column(
        enum_column(LeadStatus), default=LeadStatus.DISCOVERED
    )
    reject_reason: Mapped[RejectReason | None] = mapped_column(
        enum_column(RejectReason), nullable=True
    )
    profile: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    site: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    email_is_role: Mapped[bool] = mapped_column(Boolean, default=False)
    score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    score_reasons: Mapped[list[Any]] = mapped_column(JSON, default=list)
    profile_fetched_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
