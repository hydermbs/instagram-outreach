"""Logging setup: JSON formatter, level from settings, secret masking filter."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from outreach.config.settings import Settings

# Substrings that mark a field or message fragment as sensitive.
_SECRET_HINTS = ("password", "api_key", "secret", "token", "apikey")
_MASK = "***"

# Matches `key=value` or `"key": "value"` fragments whose key looks secret.
_INLINE_SECRET = re.compile(
    r'("?(?:\w*(?:password|api_key|secret|token|apikey)\w*)"?\s*[:=]\s*)'
    r'("[^"]*"|\'[^\']*\'|[^\s,}]+)',
    re.IGNORECASE,
)


def _looks_secret(key: str) -> bool:
    lowered = key.lower()
    return any(hint in lowered for hint in _SECRET_HINTS)


class SecretMaskingFilter(logging.Filter):
    """Mask secret-looking values in the log message and in record attributes."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = _INLINE_SECRET.sub(rf"\1{_MASK}", record.msg)
        for key in list(vars(record)):
            if _looks_secret(key):
                setattr(record, key, _MASK)
        return True


class JsonFormatter(logging.Formatter):
    _RESERVED = set(vars(logging.makeLogRecord({})))

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key, value in vars(record).items():
            if key not in self._RESERVED and not key.startswith("_"):
                payload[key] = _MASK if _looks_secret(key) else value
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


def configure_logging(settings: Settings) -> None:
    """Install a single JSON stream handler with the masking filter."""
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    handler.addFilter(SecretMaskingFilter())

    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(settings.log_level.upper())
