"""Register discovered handles as leads, deduplicating across all campaigns.

A handle is unique across the whole system (``leads.handle`` unique index), so a
handle already stored for any campaign in any status is a duplicate and is never
re-inserted. Handles on the do-not-contact list are skipped entirely.
"""

from __future__ import annotations

from pydantic import BaseModel
from sqlalchemy.orm import Session

from outreach.core.enums import EventType
from outreach.db.repositories.do_not_contact import DoNotContactRepository
from outreach.db.repositories.events import EventRepository
from outreach.db.repositories.leads import LeadRepository
from outreach.domain.lead import normalize_handle
from outreach.services.instagram_links import ParsedLink

_DNC_HANDLE_KIND = "handle"


class RegistrationSummary(BaseModel):
    new: int = 0
    duplicate: int = 0
    dnc: int = 0
    total_seen: int = 0
    new_handles: list[str] = []


def register_candidates(
    session: Session,
    *,
    campaign_id: int,
    run_id: int | None,
    links: list[ParsedLink],
) -> RegistrationSummary:
    leads = LeadRepository(session)
    events = EventRepository(session)
    dnc = DoNotContactRepository(session)

    summary = RegistrationSummary(total_seen=len(links))
    for link in links:
        handle = normalize_handle(link.handle)
        if dnc.exists(_DNC_HANDLE_KIND, handle):
            summary.dnc += 1
            continue
        lead, created = leads.get_or_create_by_handle(
            handle,
            campaign_id=campaign_id,
            defaults={"run_id": run_id, "source_url": link.source_url},
        )
        if not created:
            summary.duplicate += 1
            continue
        summary.new += 1
        summary.new_handles.append(handle)
        events.append(
            EventType.DISCOVERED,
            lead_id=lead.id,
            run_id=run_id,
            meta={"source_url": link.source_url, "from_text": link.from_text},
        )
    return summary
