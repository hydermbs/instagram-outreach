"""LLM adapter interface and shared structured-output handling."""

from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from typing import Any, ClassVar, Generic, TypeVar

from pydantic import BaseModel, ValidationError

from outreach.core.errors import ProviderError

T = TypeVar("T", bound=BaseModel)

_JSON_FENCE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)


def _extract_json(text: str) -> str:
    """Pull a JSON object out of a model reply, tolerating code fences."""
    fenced = _JSON_FENCE.search(text)
    candidate = fenced.group(1) if fenced else text
    return candidate.strip()


class LLMResponse(BaseModel):
    text: str
    input_tokens: int
    output_tokens: int
    model: str


class StructuredResponse(BaseModel, Generic[T]):
    data: T
    input_tokens: int
    output_tokens: int


class LLMClient(ABC):
    name: ClassVar[str]

    @abstractmethod
    def complete(
        self,
        system: str,
        user: str,
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> LLMResponse: ...

    def complete_structured(
        self,
        system: str,
        user: str,
        schema: type[T],
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> StructuredResponse[T]:
        """Ask for JSON matching ``schema``; retry once on invalid output."""
        instruction = (
            f"{system}\n\nReturn ONLY a JSON object matching this JSON schema, "
            f"with no prose or code fences:\n{json.dumps(schema.model_json_schema())}"
        )
        first = self.complete(instruction, user, temperature=temperature, max_tokens=max_tokens)
        parsed = self._try_parse(schema, first.text)
        if parsed is not None:
            return StructuredResponse(
                data=parsed,
                input_tokens=first.input_tokens,
                output_tokens=first.output_tokens,
            )

        repair_user = (
            f"{user}\n\nYour previous reply was not valid JSON for the schema. "
            "Return ONLY the corrected JSON object."
        )
        second = self.complete(
            instruction, repair_user, temperature=temperature, max_tokens=max_tokens
        )
        input_tokens = first.input_tokens + second.input_tokens
        output_tokens = first.output_tokens + second.output_tokens
        repaired = self._try_parse(schema, second.text)
        if repaired is None:
            raise ProviderError(
                f"LLM did not return valid JSON for {schema.__name__} after one retry."
            )
        return StructuredResponse(
            data=repaired, input_tokens=input_tokens, output_tokens=output_tokens
        )

    @staticmethod
    def _try_parse(schema: type[T], text: str) -> T | None:
        try:
            return schema.model_validate_json(_extract_json(text))
        except (ValidationError, ValueError):
            return None

    def close(self) -> None:
        return None

    def __enter__(self) -> LLMClient:
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()
