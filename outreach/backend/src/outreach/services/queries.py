"""Turn a campaign into an ordered, deduplicated list of Google queries.

Two steps: deterministic template rendering, then optional LLM expansion. The
result is normalized, forced onto ``site:instagram.com`` (unless the campaign
opts out) and capped.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from pydantic import BaseModel

from outreach.adapters.llm.base import LLMClient
from outreach.domain.campaign import CampaignConfig

_SITE_FILTER = "site:instagram.com"

# Single source of truth for query templates; a campaign may override these.
DEFAULT_QUERY_TEMPLATES: tuple[str, ...] = (
    'site:instagram.com "{niche}" "{region}"',
    'site:instagram.com "{niche}" {region} "DM"',
    'site:instagram.com "{niche}" {region} contact',
    'site:instagram.com "{niche}" {region} email',
    "site:instagram.com {niche} {region}",
)

_EXPANSION_TEMPLATE = "query_expansion.j2"
_EXPANSION_SYSTEM = "You write Google search queries to find public Instagram profiles."


class QueryExpansion(BaseModel):
    queries: list[str] = []


class _PlaceholderMap(dict[str, str]):
    """Leaves unknown ``{placeholders}`` blank instead of raising KeyError."""

    def __missing__(self, key: str) -> str:
        return ""


def generate_queries(
    campaign: CampaignConfig,
    *,
    llm: LLMClient | None = None,
    prompts_dir: str | Path = "prompts",
) -> list[str]:
    templates = campaign.query_templates or list(DEFAULT_QUERY_TEMPLATES)
    rendered = [_render_template(template, campaign) for template in templates]
    expanded = _expand_with_llm(campaign, llm, prompts_dir) if _should_expand(campaign, llm) else []
    forced = [_force_site_filter(query, campaign) for query in rendered + expanded]
    return _dedupe(query for query in forced if query)[: campaign.max_queries]


def _should_expand(campaign: CampaignConfig, llm: LLMClient | None) -> bool:
    return campaign.use_llm_expansion and llm is not None


def _render_template(template: str, campaign: CampaignConfig) -> str:
    values = _PlaceholderMap(
        niche=campaign.niche,
        region=campaign.region or "",
        language=campaign.language,
    )
    return _collapse(template.format_map(values))


def _expand_with_llm(
    campaign: CampaignConfig, llm: LLMClient | None, prompts_dir: str | Path
) -> list[str]:
    assert llm is not None  # guarded by _should_expand
    environment = Environment(
        loader=FileSystemLoader(str(prompts_dir)),
        undefined=StrictUndefined,
        autoescape=False,
    )
    prompt = environment.get_template(_EXPANSION_TEMPLATE).render(
        niche=campaign.niche,
        region=campaign.region,
        language=campaign.language,
        offer=campaign.offer.service,
        existing=campaign.query_templates,
        wanted=campaign.max_queries,
    )
    response = llm.complete_structured(_EXPANSION_SYSTEM, prompt, QueryExpansion)
    return [_collapse(query) for query in response.data.queries]


def _force_site_filter(query: str, campaign: CampaignConfig) -> str:
    if campaign.allow_non_instagram_queries or _SITE_FILTER in query.lower():
        return query
    return f"{_SITE_FILTER} {query}"


def _collapse(text: str) -> str:
    return " ".join(text.split())


def _dedupe(queries: Iterable[str]) -> list[str]:
    """Drop case-insensitive duplicates, preserving first-seen order and casing."""
    seen: set[str] = set()
    result: list[str] = []
    for query in queries:
        key = query.lower()
        if key in seen:
            continue
        seen.add(key)
        result.append(query)
    return result
