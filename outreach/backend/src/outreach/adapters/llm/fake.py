"""Deterministic in-memory LLM for tests."""

from __future__ import annotations

from collections.abc import Callable
from typing import ClassVar

from outreach.adapters.llm.base import LLMClient, LLMResponse
from outreach.core.errors import ProviderError


def _tokens(text: str) -> int:
    return max(1, len(text) // 4)


class FakeLLM(LLMClient):
    """Replays canned replies from a queue or a callable; records every call."""

    name: ClassVar[str] = "fake"

    def __init__(
        self,
        responses: list[str | LLMResponse] | None = None,
        *,
        responder: Callable[[str, str], str] | None = None,
        model: str = "fake-model",
    ) -> None:
        self._queue: list[str | LLMResponse] = list(responses or [])
        self._responder = responder
        self._model = model
        self.calls: list[dict[str, object]] = []

    def complete(
        self,
        system: str,
        user: str,
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> LLMResponse:
        self.calls.append(
            {"system": system, "user": user, "temperature": temperature, "max_tokens": max_tokens}
        )
        if self._responder is not None:
            reply: str | LLMResponse = self._responder(system, user)
        elif self._queue:
            reply = self._queue.pop(0)
        else:
            raise ProviderError("FakeLLM has no more canned responses.")

        if isinstance(reply, LLMResponse):
            return reply
        return LLMResponse(
            text=reply,
            input_tokens=_tokens(system + user),
            output_tokens=_tokens(reply),
            model=self._model,
        )
