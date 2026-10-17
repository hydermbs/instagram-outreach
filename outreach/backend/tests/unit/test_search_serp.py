from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
import respx

from outreach.adapters.search.serpapi import SerpApiSearch
from outreach.adapters.search.serper import SerperSearch
from outreach.config.settings import SearchSettings
from outreach.core.errors import ConfigError, ProviderError

FIXTURES = Path(__file__).parents[1] / "fixtures" / "search"
SERPER_URL = "https://google.serper.dev/search"
SERPAPI_URL = "https://serpapi.com/search.json"


def _load(name: str) -> dict[str, object]:
    data: dict[str, object] = json.loads((FIXTURES / name).read_text())
    return data


def _serper_settings() -> SearchSettings:
    return SearchSettings(serper_api_key="k", country="us", language="en", cost_per_call_usd=0.003)


def _serpapi_settings() -> SearchSettings:
    return SearchSettings(serpapi_api_key="k", country="us", language="en", cost_per_call_usd=0.01)


@pytest.fixture(autouse=True)
def _no_retry_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("tenacity.nap.time.sleep", lambda _seconds: None)


def test_serper_missing_key_raises_config_error_at_build() -> None:
    with pytest.raises(ConfigError):
        SerperSearch(SearchSettings(serper_api_key=None))


@respx.mock
def test_serper_request_shape_and_mapping() -> None:
    route = respx.post(SERPER_URL).mock(
        return_value=httpx.Response(200, json=_load("serper_page.json"))
    )
    provider = SerperSearch(_serper_settings())

    page = provider.search("site:instagram.com yoga", page=2, num=10, country="gb", language="fr")

    sent = json.loads(route.calls.last.request.content)
    assert sent == {
        "q": "site:instagram.com yoga",
        "num": 10,
        "page": 2,
        "gl": "gb",
        "hl": "fr",
    }
    assert route.calls.last.request.headers["X-API-KEY"] == "k"
    assert page.provider == "serper"
    assert [result.url for result in page.results] == [
        "https://www.instagram.com/jane.yoga/",
        "https://www.instagram.com/portland.flow/",
    ]
    assert page.results[0].position == 1
    assert page.has_more is False  # two results, fewer than num=10
    provider.close()


@respx.mock
def test_serper_retries_on_429_then_succeeds() -> None:
    respx.post(SERPER_URL).mock(
        side_effect=[
            httpx.Response(429),
            httpx.Response(200, json=_load("serper_page.json")),
        ]
    )
    provider = SerperSearch(_serper_settings())
    page = provider.search("q")
    assert len(page.results) == 2


@respx.mock
def test_serper_maps_401_to_provider_error() -> None:
    respx.post(SERPER_URL).mock(return_value=httpx.Response(401))
    provider = SerperSearch(_serper_settings())
    with pytest.raises(ProviderError):
        provider.search("q")


@respx.mock
def test_serpapi_request_shape_pagination_and_mapping() -> None:
    route = respx.get(SERPAPI_URL).mock(
        return_value=httpx.Response(200, json=_load("serpapi_page.json"))
    )
    provider = SerpApiSearch(_serpapi_settings())

    page = provider.search("yoga", page=3, num=10)

    params = route.calls.last.request.url.params
    assert params["q"] == "yoga"
    assert params["start"] == "20"  # (page-1) * num
    assert params["num"] == "10"
    assert params["api_key"] == "k"
    assert page.provider == "serpapi"
    assert len(page.results) == 2
    provider.close()


@respx.mock
def test_serpapi_maps_403_to_provider_error() -> None:
    respx.get(SERPAPI_URL).mock(return_value=httpx.Response(403))
    provider = SerpApiSearch(_serpapi_settings())
    with pytest.raises(ProviderError):
        provider.search("q")
