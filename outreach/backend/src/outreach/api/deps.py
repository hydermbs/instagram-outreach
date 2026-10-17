"""Shared FastAPI dependencies."""

from __future__ import annotations

from outreach.config.settings import Settings, get_settings
from outreach.db.session import get_session

__all__ = ["get_session", "settings_dependency"]


def settings_dependency() -> Settings:
    return get_settings()
