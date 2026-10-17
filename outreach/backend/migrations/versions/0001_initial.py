"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-10-13
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Shared MySQL table options.
_TABLE_KW = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
    "mysql_collate": "utf8mb4_0900_ai_ci",
}


def _pk() -> sa.Column:
    return sa.Column(
        "id", mysql.BIGINT(unsigned=True), autoincrement=True, primary_key=True
    )


def _fk(name: str, target: str, *, nullable: bool = False) -> sa.Column:
    return sa.Column(
        name, mysql.BIGINT(unsigned=True), sa.ForeignKey(target), nullable=nullable
    )


def _dt(name: str, *, nullable: bool = False) -> sa.Column:
    return sa.Column(name, mysql.DATETIME(fsp=6), nullable=nullable)


def upgrade() -> None:
    op.create_table(
        "campaigns",
        _pk(),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("niche", sa.String(255), nullable=False),
        sa.Column("region", sa.String(255), nullable=True),
        sa.Column("offer", sa.JSON(), nullable=False),
        sa.Column("tone", sa.String(64), nullable=False),
        sa.Column("query_templates", sa.JSON(), nullable=False),
        sa.Column("criteria", sa.JSON(), nullable=False),
        sa.Column("threshold", sa.Integer(), nullable=False),
        sa.Column("daily_cap", sa.Integer(), nullable=True),
        sa.Column("channels", sa.JSON(), nullable=False),
        sa.Column("language", sa.String(16), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        _dt("created_at"),
        _dt("updated_at"),
        sa.UniqueConstraint("name", name="uq_campaigns_name"),
        **_TABLE_KW,
    )

    op.create_table(
        "runs",
        _pk(),
        _fk("campaign_id", "campaigns.id"),
        sa.Column("status", sa.String(32), nullable=False),
        _dt("started_at", nullable=True),
        _dt("finished_at", nullable=True),
        sa.Column("limit_leads", sa.Integer(), nullable=True),
        sa.Column("dry_run", sa.Boolean(), nullable=False),
        sa.Column("stats", sa.JSON(), nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
        _dt("created_at"),
        _dt("updated_at"),
        **_TABLE_KW,
    )

    op.create_table(
        "leads",
        _pk(),
        _fk("campaign_id", "campaigns.id"),
        _fk("run_id", "runs.id", nullable=True),
        sa.Column("handle", sa.String(64), nullable=False),
        sa.Column("source_url", sa.String(1024), nullable=True),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("reject_reason", sa.String(32), nullable=True),
        sa.Column("profile", sa.JSON(), nullable=False),
        sa.Column("site", sa.JSON(), nullable=False),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("email_is_role", sa.Boolean(), nullable=False),
        sa.Column("score", sa.Integer(), nullable=True),
        sa.Column("score_reasons", sa.JSON(), nullable=False),
        _dt("profile_fetched_at", nullable=True),
        _dt("created_at"),
        _dt("updated_at"),
        sa.UniqueConstraint("handle", name="uq_leads_handle"),
        **_TABLE_KW,
    )
    op.create_index("ix_leads_campaign_id_status", "leads", ["campaign_id", "status"])
    op.create_index("ix_leads_email", "leads", ["email"])

    op.create_table(
        "messages",
        _pk(),
        _fk("lead_id", "leads.id"),
        sa.Column("sequence_no", sa.Integer(), nullable=False),
        sa.Column("channel", sa.String(32), nullable=False),
        sa.Column("subject", sa.String(255), nullable=True),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("facts_used", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        _dt("approved_at", nullable=True),
        _dt("sent_at", nullable=True),
        sa.Column("idempotency_key", sa.String(128), nullable=False),
        _dt("created_at"),
        _dt("updated_at"),
        sa.UniqueConstraint("idempotency_key", name="uq_messages_idempotency_key"),
        sa.UniqueConstraint("lead_id", "sequence_no", name="uq_messages_lead_id_sequence_no"),
        **_TABLE_KW,
    )

    op.create_table(
        "events",
        _pk(),
        _fk("lead_id", "leads.id", nullable=True),
        _fk("run_id", "runs.id", nullable=True),
        sa.Column("type", sa.String(32), nullable=False),
        _dt("at"),
        sa.Column("meta", sa.JSON(), nullable=False),
        **_TABLE_KW,
    )
    op.create_index("ix_events_lead_id_at", "events", ["lead_id", "at"])

    op.create_table(
        "do_not_contact",
        _pk(),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("value", sa.String(255), nullable=False),
        sa.Column("reason", sa.String(255), nullable=True),
        _dt("created_at"),
        sa.UniqueConstraint("kind", "value", name="uq_do_not_contact_kind_value"),
        **_TABLE_KW,
    )

    op.create_table(
        "send_queue",
        _pk(),
        _fk("message_id", "messages.id"),
        _dt("not_before", nullable=True),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("state", sa.String(16), nullable=False),
        _dt("created_at"),
        _dt("updated_at"),
        sa.UniqueConstraint("message_id", name="uq_send_queue_message_id"),
        **_TABLE_KW,
    )


def downgrade() -> None:
    op.drop_table("send_queue")
    op.drop_table("do_not_contact")
    op.drop_index("ix_events_lead_id_at", table_name="events")
    op.drop_table("events")
    op.drop_table("messages")
    op.drop_index("ix_leads_email", table_name="leads")
    op.drop_index("ix_leads_campaign_id_status", table_name="leads")
    op.drop_table("leads")
    op.drop_table("runs")
    op.drop_table("campaigns")
