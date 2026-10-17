from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from outreach.db.models.message import Message


class MessageRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, message_id: int) -> Message | None:
        return self.session.get(Message, message_id)

    def get_by_idempotency_key(self, key: str) -> Message | None:
        return self.session.scalars(
            select(Message).where(Message.idempotency_key == key)
        ).one_or_none()

    def create(self, *, lead_id: int, idempotency_key: str, **fields: Any) -> Message:
        message = Message(lead_id=lead_id, idempotency_key=idempotency_key, **fields)
        self.session.add(message)
        self.session.flush()
        return message

    def update_status(self, message_id: int, status: str) -> Message | None:
        message = self.get(message_id)
        if message is None:
            return None
        message.status = status
        return message

    def list_by_lead(self, lead_id: int) -> list[Message]:
        stmt = select(Message).where(Message.lead_id == lead_id).order_by(Message.sequence_no)
        return list(self.session.scalars(stmt))
