"""Anthropic implementation of the LLM adapter."""

from __future__ import annotations

from typing import ClassVar

from outreach.adapters.llm.base import LLMClient, LLMResponse
from outreach.config.settings import LlmSettings
from outreach.core.errors import ConfigError, ProviderError, RateLimitedError
from outreach.core.registry import register


@register("llm", "anthropic")
class AnthropicLLM(LLMClient):
    name: ClassVar[str] = "anthropic"

    def __init__(self, settings: LlmSettings) -> None:
        import anthropic

        if not settings.api_key:
            raise ConfigError("LLM__API_KEY is required for the anthropic provider.")
        if not settings.model:
            raise ConfigError("LLM__MODEL is required for the anthropic provider.")
        self._settings = settings
        self._sdk = anthropic
        self._client = anthropic.Anthropic(
            api_key=settings.api_key.get_secret_value(),
            timeout=settings.timeout_s,
            max_retries=0,
        )

    def complete(
        self,
        system: str,
        user: str,
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        try:
            message = self._client.messages.create(
                model=self._settings.model,
                system=system,
                messages=[{"role": "user", "content": user}],
                temperature=(
                    temperature if temperature is not None else self._settings.temperature
                ),
                max_tokens=max_tokens or self._settings.max_output_tokens,
            )
        except self._sdk.RateLimitError as error:
            raise RateLimitedError(str(error)) from error
        except self._sdk.APIError as error:
            raise ProviderError(str(error)) from error

        text = "".join(block.text for block in message.content if block.type == "text")
        return LLMResponse(
            text=text,
            input_tokens=message.usage.input_tokens,
            output_tokens=message.usage.output_tokens,
            model=message.model,
        )

    def close(self) -> None:
        self._client.close()
