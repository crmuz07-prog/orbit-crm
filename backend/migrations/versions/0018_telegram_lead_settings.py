"""telegram_lead_settings: on/off, filters, stage / owner / round robin and status of the Convers Telegram listener

Revision ID: 0018
Revises: 0017
Create Date: 2026-12-15 12:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

import app.core.db

revision: str = "0018"
down_revision: str | None = "0017"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None

WHEN = app.core.db.UTCDateTime()


def upgrade() -> None:
    op.create_table(
        "telegram_lead_settings",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("workspace_id", sa.String(36), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("stage_id", sa.String(36), sa.ForeignKey("pipeline_stages.id", ondelete="SET NULL"), nullable=True),
        sa.Column("owner_id", sa.String(36), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("rotation_user_ids", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("rotation_cursor", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("filter_tags", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("filter_ad", sa.String(200), nullable=True),
        sa.Column("require_phone", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("since", WHEN, nullable=True),
        sa.Column("heartbeat_at", WHEN, nullable=True),
        sa.Column("last_lead_at", WHEN, nullable=True),
        sa.Column("last_error", sa.String(500), nullable=True),
        sa.Column("last_error_at", WHEN, nullable=True),
        sa.Column("skipped", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", WHEN, nullable=False),
        sa.Column("updated_at", WHEN, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("telegram_lead_settings")
