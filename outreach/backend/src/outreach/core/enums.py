"""Canonical enums. These names are used across the whole codebase."""

from __future__ import annotations

from enum import Enum


class LeadStatus(str, Enum):
    DISCOVERED = "discovered"
    REJECTED = "rejected"
    ENRICHED = "enriched"
    BELOW_THRESHOLD = "below_threshold"
    QUALIFIED = "qualified"
    DRAFTED = "drafted"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    SENT = "sent"
    SENT_MANUAL = "sent_manual"
    REPLIED = "replied"
    UNSUBSCRIBED = "unsubscribed"
    ERROR = "error"


class Channel(str, Enum):
    EMAIL = "email"
    DM = "dm"


class RejectReason(str, Enum):
    DUPLICATE = "duplicate"
    INVALID_URL = "invalid_url"
    NOT_PROFILE = "not_profile"
    PRIVATE_ACCOUNT = "private_account"
    NOT_FOUND = "not_found"
    FETCH_BLOCKED = "fetch_blocked"
    BELOW_THRESHOLD = "below_threshold"
    DO_NOT_CONTACT = "do_not_contact"
    DRAFT_FAILED = "draft_failed"
    REVIEW_REJECTED = "review_rejected"
    SEND_FAILED = "send_failed"
    OTHER = "other"


class EventType(str, Enum):
    DISCOVERED = "discovered"
    VALIDATED = "validated"
    REJECTED = "rejected"
    ENRICHED = "enriched"
    SCORED = "scored"
    DRAFTED = "drafted"
    APPROVED = "approved"
    EDITED = "edited"
    REVIEW_REJECTED = "review_rejected"
    QUEUED = "queued"
    SENT = "sent"
    SENT_MANUAL = "sent_manual"
    FAILED = "failed"
    REPLIED = "replied"
    UNSUBSCRIBED = "unsubscribed"
