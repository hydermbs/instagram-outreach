"""OpenAI implementation of the LLM adapter."""

from __future__ import annotations

from typing import ClassVar

from outreach.adapters.llm.base import LLMClient, LLMResponse
from outreach.config.settings import LlmSettings
from outreach.core.errors import ConfigError, ProviderError, RateLimitedError
from outreach.core.registry import register


@register("llm", "openai")
class OpenAILLM(LLMClient):
    name: ClassVar[str] = "openai"
    requires_api_key: ClassVar[bool] = True

    def __init__(self, settings: LlmSettings) -> None:
        import openai

        if self.requires_api_key and not settings.api_key:
            raise ConfigError(f"LLM__API_KEY is required for the {self.name} provider.")
        if not settings.model:
            raise ConfigError(f"LLM__MODEL is required for the {self.name} provider.")
        self._settings = settings
        self._sdk = openai
        self._client = openai.OpenAI(
            api_key=settings.api_key.get_secret_value() if settings.api_key else "unused",
            base_url=settings.base_url,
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
            completion = self._client.chat.completions.create(
                model=self._settings.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=(
                    temperature if temperature is not None else self._settings.temperature
                ),
                max_tokens=max_tokens or self._settings.max_output_tokens,
            )
        except self._sdk.RateLimitError as error:
            raise RateLimitedError(str(error)) from error
        except self._sdk.OpenAIError as error:
            raise ProviderError(str(error)) from error

        choice = completion.choices[0]
        usage = completion.usage
        return LLMResponse(
            text=choice.message.content or "",
            input_tokens=usage.prompt_tokens if usage else 0,
            output_tokens=usage.completion_tokens if usage else 0,
            model=completion.model,
        )

    def close(self) -> None:
        self._client.close()
