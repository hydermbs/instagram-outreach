from __future__ import annotations

import json
from pathlib import Path

from outreach.adapters.llm.fake import FakeLLM
from outreach.domain.campaign import CampaignConfig, OfferConfig
from outreach.services.queries import DEFAULT_QUERY_TEMPLATES, generate_queries

PROMPTS_DIR = Path(__file__).parents[3] / "prompts"


def _campaign(**overrides: object) -> CampaignConfig:
    base: dict[str, object] = {
        "name": "c",
        "niche": "yoga teachers",
        "region": "Portland",
        "offer": OfferConfig(service="newsletters"),
    }
    base.update(overrides)
    return CampaignConfig.model_validate(base)


def test_renders_campaign_templates() -> None:
    campaign = _campaign(query_templates=['site:instagram.com "{niche}" {region}'])
    queries = generate_queries(campaign)
    assert queries == ['site:instagram.com "yoga teachers" Portland']


def test_falls_back_to_defaults_when_no_templates() -> None:
    queries = generate_queries(_campaign(query_templates=[]))
    assert len(queries) == len(DEFAULT_QUERY_TEMPLATES)
    assert all("yoga teachers" in query for query in queries)


def test_collapses_whitespace_from_missing_region() -> None:
    campaign = _campaign(region=None, query_templates=["site:instagram.com {niche}  {region}"])
    assert generate_queries(campaign) == ["site:instagram.com yoga teachers"]


def test_enforces_site_filter_by_prepending() -> None:
    campaign = _campaign(query_templates=["{niche} {region} instagram"])
    assert generate_queries(campaign) == ["site:instagram.com yoga teachers Portland instagram"]


def test_allows_non_instagram_queries_when_opted_in() -> None:
    campaign = _campaign(
        query_templates=["{niche} directory"], allow_non_instagram_queries=True
    )
    assert generate_queries(campaign) == ["yoga teachers directory"]


def test_removes_case_insensitive_duplicates() -> None:
    campaign = _campaign(query_templates=["site:instagram.com Yoga", "site:instagram.com YOGA"])
    assert generate_queries(campaign) == ["site:instagram.com Yoga"]


def test_caps_at_max_queries() -> None:
    templates = [f"site:instagram.com {n}" for n in range(20)]
    campaign = _campaign(query_templates=templates, max_queries=5)
    assert len(generate_queries(campaign)) == 5


def test_merges_llm_expansion_after_templates() -> None:
    reply = json.dumps({"queries": ["extra one", "site:instagram.com extra two"]})
    llm = FakeLLM([reply])
    campaign = _campaign(
        query_templates=["site:instagram.com {niche}"], use_llm_expansion=True
    )
    queries = generate_queries(campaign, llm=llm, prompts_dir=PROMPTS_DIR)
    assert queries == [
        "site:instagram.com yoga teachers",
        "site:instagram.com extra one",
        "site:instagram.com extra two",
    ]
    assert len(llm.calls) == 1


def test_llm_not_called_when_expansion_disabled() -> None:
    llm = FakeLLM([])
    campaign = _campaign(query_templates=["site:instagram.com {niche}"], use_llm_expansion=False)
    generate_queries(campaign, llm=llm, prompts_dir=PROMPTS_DIR)
    assert llm.calls == []
