"""Lead-side domain models and the single handle-normalization function."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


def normalize_handle(raw: str) -> str:
    """Normalize any Instagram handle or profile URL to a bare lowercase handle.

    Accepts ``@Foo.Bar``, ``FOO``, ``foo/``, and full URLs like
    ``https://www.instagram.com/foo.bar/?hl=en``. Raises ``ValueError`` when
    nothing usable remains.
    """
    value = raw.strip()
    if "instagram.com" in value.lower():
        after = value.lower().split("instagram.com", 1)[1]
        value = after.lstrip("/").split("?")[0].split("#")[0].split("/")[0]
    value = value.strip().strip("/").lstrip("@").strip()
    if not value:
        raise ValueError(f"Cannot derive a handle from {raw!r}.")
    return value.lower()


class Profile(BaseModel):
    display_name: str | None = None
    bio: str | None = None
    followers: int | None = None
    following: int | None = None
    posts: int | None = None
    link_in_bio: str | None = None
    external_urls: list[str] = Field(default_factory=list)
    is_private: bool = False
    is_verified: bool = False
    raw: dict[str, Any] = Field(default_factory=dict)


class SiteInfo(BaseModel):
    emails: list[str] = Field(default_factory=list)
    services: list[str] = Field(default_factory=list)
    quality_note: str | None = None
    pages_fetched: list[str] = Field(default_factory=list)


class ScoreResult(BaseModel):
    score: int = Field(ge=0, le=100)
    reasons: list[str] = Field(default_factory=list)
    flags: list[str] = Field(default_factory=list)
