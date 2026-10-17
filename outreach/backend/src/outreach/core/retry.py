"""Tenacity helpers. Retry only transient provider errors."""

from __future__ import annotations

from collections.abc import Callable

from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_random_exponential,
)

from outreach.core.errors import ProviderError, RateLimitedError

# Transient failures worth retrying. NotFoundError / ConfigError are permanent
# and deliberately excluded.
_TRANSIENT = (RateLimitedError,)


def with_retries[T](
    func: Callable[..., T],
    *,
    max_attempts: int = 3,
    max_wait_s: float = 30.0,
) -> Callable[..., T]:
    """Wrap ``func`` so transient errors are retried with jittered backoff."""
    wrapped = retry(
        retry=retry_if_exception_type(_TRANSIENT),
        wait=wait_random_exponential(multiplier=1, max=max_wait_s),
        stop=stop_after_attempt(max_attempts),
        reraise=True,
    )(func)
    return wrapped


def is_transient(error: BaseException) -> bool:
    return isinstance(error, _TRANSIENT)


def is_permanent(error: BaseException) -> bool:
    return isinstance(error, ProviderError) and not is_transient(error)
