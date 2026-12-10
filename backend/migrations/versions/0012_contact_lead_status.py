"""contact lead status (client funnel)

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-10 12:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0012"
down_revision: str | None = "0011"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    # Existing contacts start at "new"; the funnel derives later stages from their deals.
    with op.batch_alter_table("contacts") as batch_op:
        batch_op.add_column(sa.Column("lead_status", sa.String(20), nullable=False, server_default="new"))


def downgrade() -> None:
    with op.batch_alter_table("contacts") as batch_op:
        batch_op.drop_column("lead_status")
