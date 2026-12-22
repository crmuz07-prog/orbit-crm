"""deals.size / deals.thickness; pipeline_stages.asks_result (deal stages named "…100%…" ask for the final kg and amount)

Revision ID: 0023
Revises: 0022
Create Date: 2026-12-22 10:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0023"
down_revision: str | None = "0022"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("deals") as batch_op:
        batch_op.add_column(sa.Column("size", sa.String(60), nullable=True))
        batch_op.add_column(sa.Column("thickness", sa.String(120), nullable=True))
    with op.batch_alter_table("pipeline_stages") as batch_op:
        batch_op.add_column(sa.Column("asks_result", sa.Boolean(), nullable=False, server_default=sa.false()))
    deal_pipelines = sa.select(sa.column("id")).select_from(sa.table("pipelines")).where(sa.column("kind") == "deals")
    stages = sa.table("pipeline_stages", sa.column("pipeline_id", sa.String), sa.column("name", sa.String), sa.column("asks_result", sa.Boolean))
    # "100% TOLOV QILDI…" — LIKE needs the percent sign escaped.
    op.execute(stages.update().where(stages.c.pipeline_id.in_(deal_pipelines), stages.c.name.like("%100!%%", escape="!")).values(asks_result=True))


def downgrade() -> None:
    with op.batch_alter_table("pipeline_stages") as batch_op:
        batch_op.drop_column("asks_result")
    with op.batch_alter_table("deals") as batch_op:
        batch_op.drop_column("thickness")
        batch_op.drop_column("size")
