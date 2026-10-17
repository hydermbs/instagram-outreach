"""Build the configured LLM client."""

from __future__ import annotations

from outreach.adapters.llm import anthropic, openai, openai_compatible  # noqa: F401
from outreach.adapters.llm.base import LLMClient
from outreach.config.settings import Settings
from outreach.core.registry import get


def build_llm(settings: Settings) -> LLMClient:
    implementation = get("llm", settings.llm.provider)
    client = implementation(settings.llm)
    assert isinstance(client, LLMClient)
    return client
