from __future__ import annotations

from pathlib import Path

import pytest

from outreach.core.enums import Channel
from outreach.domain.campaign import CampaignConfig
from outreach.domain.lead import Profile, normalize_handle

EXAMPLE_YAML = Path(__file__).parents[3] / "campaigns" / "example.yaml"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("@Foo.Bar ", "foo.bar"),
        ("FOO", "foo"),
        ("foo/", "foo"),
        ("https://www.instagram.com/foo.bar/", "foo.bar"),
        ("http://instagram.com/Foo/?hl=en", "foo"),
    ],
)
def test_normalize_handle(raw: str, expected: str) -> None:
    assert normalize_handle(raw) == expected


def test_normalize_handle_rejects_empty() -> None:
    with pytest.raises(ValueError):
        normalize_handle("@ ")


def test_profile_json_roundtrip() -> None:
    profile = Profile(display_name="X", followers=10, external_urls=["https://a.test"])
    assert Profile.model_validate_json(profile.model_dump_json()) == profile


def test_campaign_config_loads_example_and_roundtrips() -> None:
    config = CampaignConfig.from_yaml(EXAMPLE_YAML)
    assert config.niche
    assert Channel.EMAIL in config.channels
    assert 0 <= config.threshold <= 100

    roundtripped = CampaignConfig.model_validate(config.model_dump(mode="json"))
    assert roundtripped == config


def test_campaign_rejects_empty_niche() -> None:
    with pytest.raises(ValueError):
        CampaignConfig.model_validate({"name": "c", "niche": "  ", "offer": {"service": "s"}})
