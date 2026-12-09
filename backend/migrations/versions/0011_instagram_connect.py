"""instagram one-click connect

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-09 12:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0011"
down_revision: str | None = "0010"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    # Connections made with "Connect with Facebook": which Page / Instagram account, and the Pages to pick from.
    with op.batch_alter_table("instagram_integrations") as batch_op:
        batch_op.add_column(sa.Column("ig_username", sa.String(100), nullable=True))
        batch_op.add_column(sa.Column("page_id", sa.String(64), nullable=True))
        batch_op.add_column(sa.Column("page_name", sa.String(200), nullable=True))
        batch_op.add_column(sa.Column("pending_pages", sa.Text(), nullable=True))
        batch_op.create_index("ix_instagram_integrations_page_id", ["page_id"])
        batch_op.create_index("ix_instagram_integrations_ig_account_id", ["ig_account_id"])


def downgrade() -> None:
    with op.batch_alter_table("instagram_integrations") as batch_op:
        batch_op.drop_index("ix_instagram_integrations_ig_account_id")
        batch_op.drop_index("ix_instagram_integrations_page_id")
        for column in ("pending_pages", "page_name", "page_id", "ig_username"):
            batch_op.drop_column(column)
