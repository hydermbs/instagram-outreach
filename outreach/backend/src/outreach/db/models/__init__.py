"""Importing this package registers every table on ``Base.metadata``."""

from outreach.db.base import Base
from outreach.db.models.campaign import Campaign
from outreach.db.models.do_not_contact import DoNotContact
from outreach.db.models.event import Event
from outreach.db.models.lead import Lead
from outreach.db.models.message import Message
from outreach.db.models.run import Run
from outreach.db.models.send_queue import SendQueueItem

__all__ = [
    "Base",
    "Campaign",
    "DoNotContact",
    "Event",
    "Lead",
    "Message",
    "Run",
    "SendQueueItem",
]
