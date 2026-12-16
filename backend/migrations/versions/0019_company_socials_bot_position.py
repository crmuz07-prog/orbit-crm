"""companies.telegram / companies.instagram; telegram_lead_settings.last_message_id (stored listener position)

Revision ID: 0019
Revises: 0018
Create Date: 2026-12-16 10:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0019"
down_revision: str | None = "0018"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("companies") as batch_op:
        batch_op.add_column(sa.Column("telegram", sa.String(100), nullable=True))
        batch_op.add_column(sa.Column("instagram", sa.String(100), nullable=True))
    with op.batch_alter_table("telegram_lead_settings") as batch_op:
        batch_op.add_column(sa.Column("last_message_id", sa.BigInteger(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("telegram_lead_settings") as batch_op:
        batch_op.drop_column("last_message_id")
    with op.batch_alter_table("companies") as batch_op:
        batch_op.drop_column("instagram")
        batch_op.drop_column("telegram")
