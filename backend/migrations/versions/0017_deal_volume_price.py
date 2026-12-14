"""deals.volume_kg and deals.price_per_kg (goods sold by weight)

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-14 18:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0017"
down_revision: str | None = "0016"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("deals") as batch_op:
        batch_op.add_column(sa.Column("volume_kg", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("price_per_kg", sa.Float(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("deals") as batch_op:
        batch_op.drop_column("price_per_kg")
        batch_op.drop_column("volume_kg")
