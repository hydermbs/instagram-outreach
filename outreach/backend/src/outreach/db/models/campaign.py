from __future__ import annotations

from typing import Any

from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from outreach.db.base import Base, IntPk, TimestampMixin


class Campaign(TimestampMixin, Base):
    __tablename__ = "campaigns"

    id: Mapped[IntPk]
    name: Mapped[str] = mapped_column(String(255), unique=True)
    niche: Mapped[str] = mapped_column(String(255))
    region: Mapped[str | None] = mapped_column(String(255), nullable=True)
    offer: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    tone: Mapped[str] = mapped_column(String(64), default="friendly")
    query_templates: Mapped[list[Any]] = mapped_column(JSON, default=list)
    criteria: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    threshold: Mapped[int] = mapped_column(Integer, default=60)
    daily_cap: Mapped[int | None] = mapped_column(Integer, nullable=True)
    channels: Mapped[list[Any]] = mapped_column(JSON, default=list)
    language: Mapped[str] = mapped_column(String(16), default="en")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    use_llm_expansion: Mapped[bool] = mapped_column(Boolean, default=False)
    max_queries: Mapped[int] = mapped_column(Integer, default=12)
    allow_non_instagram_queries: Mapped[bool] = mapped_column(Boolean, default=False)
