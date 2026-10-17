"""Draft message domain model."""

from __future__ import annotations

from pydantic import BaseModel, Field

from outreach.core.enums import Channel


class Draft(BaseModel):
    channel: Channel
    subject: str | None = None
    body: str
    facts_used: list[str] = Field(default_factory=list)
