"""Campaign configuration models, loadable from YAML."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field, field_validator

from outreach.core.enums import Channel


class OfferConfig(BaseModel):
    service: str
    price_anchor: str | None = None
    link: str | None = None


class CriteriaConfig(BaseModel):
    must_have: list[str] = Field(default_factory=list)
    nice_to_have: list[str] = Field(default_factory=list)
    disqualifiers: list[str] = Field(default_factory=list)


class CampaignConfig(BaseModel):
    name: str
    niche: str
    region: str | None = None
    offer: OfferConfig
    tone: str = "friendly"
    query_templates: list[str] = Field(default_factory=list)
    criteria: CriteriaConfig = Field(default_factory=CriteriaConfig)
    threshold: int = Field(default=60, ge=0, le=100)
    daily_cap: int | None = None
    channels: list[Channel] = Field(default_factory=lambda: [Channel.EMAIL])
    language: str = "en"
    use_llm_expansion: bool = False
    max_queries: int = Field(default=12, ge=1)
    allow_non_instagram_queries: bool = False

    @field_validator("niche")
    @classmethod
    def _niche_not_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("niche must not be empty.")
        return value

    @classmethod
    def from_yaml(cls, path: str | Path) -> CampaignConfig:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        return cls.model_validate(data)
