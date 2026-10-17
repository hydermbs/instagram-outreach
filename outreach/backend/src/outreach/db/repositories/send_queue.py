from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from outreach.db.models.send_queue import SendQueueItem


class SendQueueRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, item_id: int) -> SendQueueItem | None:
        return self.session.get(SendQueueItem, item_id)

    def enqueue(self, *, message_id: int, not_before: datetime | None = None) -> SendQueueItem:
        item = SendQueueItem(message_id=message_id, not_before=not_before)
        self.session.add(item)
        self.session.flush()
        return item

    def update_state(
        self, item_id: int, state: str, *, last_error: str | None = None
    ) -> SendQueueItem | None:
        item = self.get(item_id)
        if item is None:
            return None
        item.state = state
        if last_error is not None:
            item.last_error = last_error
        return item

    def list_by_state(self, state: str) -> list[SendQueueItem]:
        stmt = select(SendQueueItem).where(SendQueueItem.state == state)
        return list(self.session.scalars(stmt))
