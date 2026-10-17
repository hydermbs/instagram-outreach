"""OpenAI-compatible endpoint (local or hosted gateway) via a configurable BASE_URL."""

from __future__ import annotations

from typing import ClassVar

from outreach.adapters.llm.openai import OpenAILLM
from outreach.config.settings import LlmSettings
from outreach.core.errors import ConfigError
from outreach.core.registry import register


@register("llm", "openai_compatible")
class OpenAICompatibleLLM(OpenAILLM):
    name: ClassVar[str] = "openai_compatible"
    # Gateways often accept any token; the base URL is what matters.
    requires_api_key: ClassVar[bool] = False

    def __init__(self, settings: LlmSettings) -> None:
        if not settings.base_url:
            raise ConfigError("LLM__BASE_URL is required for the openai_compatible provider.")
        super().__init__(settings)
