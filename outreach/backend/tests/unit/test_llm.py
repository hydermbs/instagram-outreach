from __future__ import annotations

import pytest
from pydantic import BaseModel

from outreach.adapters.llm import factory  # noqa: F401 - registers implementations
from outreach.adapters.llm.fake import FakeLLM
from outreach.core.errors import ConfigError, ProviderError
from outreach.core.registry import get, names


class _Out(BaseModel):
    value: int


def test_registry_has_all_llm_providers() -> None:
    assert set(names("llm")) >= {"anthropic", "openai", "openai_compatible"}


def test_unknown_provider_raises_config_error() -> None:
    with pytest.raises(ConfigError):
        get("llm", "does-not-exist")


def test_fake_queue_and_call_recording() -> None:
    fake = FakeLLM(["hello"])
    response = fake.complete("system", "user")
    assert response.text == "hello"
    assert fake.calls[0]["user"] == "user"


def test_structured_retries_once_on_invalid_json() -> None:
    fake = FakeLLM(["this is not json", '{"value": 5}'])
    result = fake.complete_structured("system", "user", _Out)
    assert result.data.value == 5
    assert len(fake.calls) == 2
    assert result.input_tokens > 0


def test_structured_raises_after_failed_retry() -> None:
    fake = FakeLLM(["nope", "still nope"])
    with pytest.raises(ProviderError):
        fake.complete_structured("system", "user", _Out)
