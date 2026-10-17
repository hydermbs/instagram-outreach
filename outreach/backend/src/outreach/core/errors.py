"""Typed exceptions. Adapters raise only these, never raw library errors."""

from __future__ import annotations


class OutreachError(Exception):
    """Base class for every error this project raises deliberately."""


class ConfigError(OutreachError):
    """Invalid or missing configuration (unknown provider, missing key)."""


class ProviderError(OutreachError):
    """An external provider failed in a way that is not specifically classified."""


class RateLimitedError(ProviderError):
    """The provider reported throttling. Transient: safe to retry with backoff."""


class BlockedError(ProviderError):
    """The provider blocked the request (bot detection, consent wall). Back off."""


class NotFoundError(ProviderError):
    """The requested resource does not exist. Permanent: do not retry."""


class BudgetExceededError(OutreachError):
    """A paid call would exceed the configured per-run spend cap."""
