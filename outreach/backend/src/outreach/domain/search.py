"""Search domain models (provider-agnostic)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class SearchResult(BaseModel):
    title: str
    url: str
    snippet: str | None = None
    position: int = 0


class SearchPage(BaseModel):
    query: str
    page: int = 1
    results: list[SearchResult] = Field(default_factory=list)
    provider: str | None = None
    has_more: bool = False
