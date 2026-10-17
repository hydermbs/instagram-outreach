from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from outreach.db.models.run import Run


class RunRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, run_id: int) -> Run | None:
        return self.session.get(Run, run_id)

    def create(self, *, campaign_id: int, **fields: Any) -> Run:
        run = Run(campaign_id=campaign_id, **fields)
        self.session.add(run)
        self.session.flush()
        return run

    def set_status(self, run_id: int, status: str, *, error: str | None = None) -> Run | None:
        run = self.get(run_id)
        if run is None:
            return None
        run.status = status
        if error is not None:
            run.error = error
        return run

    def list_by_campaign(self, campaign_id: int) -> list[Run]:
        stmt = select(Run).where(Run.campaign_id == campaign_id).order_by(Run.id.desc())
        return list(self.session.scalars(stmt))
