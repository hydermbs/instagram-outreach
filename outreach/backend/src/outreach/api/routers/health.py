"""Health endpoint. The only route defined in Phase 0."""

from __future__ import annotations

from fastapi import APIRouter

from outreach.config.settings import get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, object]:
    settings = get_settings()
    return {"status": "ok", "problems": settings.validate_runtime()}
