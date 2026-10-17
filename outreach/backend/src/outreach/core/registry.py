"""Generic adapter registry.

Implementation modules decorate their class with ``@register(family, name)``.
Factories import those modules so the decorators run, then call ``get`` to pull
the class back out by the name chosen in settings.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TypeVar

from outreach.core.errors import ConfigError

T = TypeVar("T", bound=type)

_REGISTRY: dict[str, dict[str, type]] = {}


def register(family: str, name: str) -> Callable[[T], T]:
    def decorator(cls: T) -> T:
        _REGISTRY.setdefault(family, {})[name] = cls
        return cls

    return decorator


def get(family: str, name: str) -> type:
    implementations = _REGISTRY.get(family, {})
    if name not in implementations:
        valid = ", ".join(sorted(implementations)) or "(none registered)"
        raise ConfigError(f"Unknown {family} provider '{name}'. Valid names: {valid}.")
    return implementations[name]


def names(family: str) -> list[str]:
    return sorted(_REGISTRY.get(family, {}))
