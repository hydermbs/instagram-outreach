from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from outreach.db.models.do_not_contact import DoNotContact


class DoNotContactRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def exists(self, kind: str, value: str) -> bool:
        stmt = select(DoNotContact.id).where(
            DoNotContact.kind == kind, DoNotContact.value == value.lower()
        )
        return self.session.scalars(stmt).first() is not None

    def add(self, kind: str, value: str, *, reason: str | None = None) -> DoNotContact:
        """Idempotent: adding an existing (kind, value) returns the stored row."""
        normalized = value.lower()
        entry = DoNotContact(kind=kind, value=normalized, reason=reason)
        try:
            with self.session.begin_nested():
                self.session.add(entry)
                self.session.flush()
        except IntegrityError:
            existing = self.session.scalars(
                select(DoNotContact).where(
                    DoNotContact.kind == kind, DoNotContact.value == normalized
                )
            ).one()
            return existing
        return entry
