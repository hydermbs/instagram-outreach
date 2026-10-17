"""campaign query-generation fields

Adds use_llm_expansion, max_queries and allow_non_instagram_queries to campaigns.

Revision ID: 0002_campaign_query_fields
Revises: 0001_initial
Create Date: 2026-10-17
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_campaign_query_fields"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "campaigns",
        sa.Column("use_llm_expansion", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "campaigns",
        sa.Column("max_queries", sa.Integer(), nullable=False, server_default="12"),
    )
    op.add_column(
        "campaigns",
        sa.Column(
            "allow_non_instagram_queries",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )


def downgrade() -> None:
    op.drop_column("campaigns", "allow_non_instagram_queries")
    op.drop_column("campaigns", "max_queries")
    op.drop_column("campaigns", "use_llm_expansion")
