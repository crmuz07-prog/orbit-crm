"""pipeline_stages.remind_days / remind_time: a follow-up task when a client enters the stage ("Qayta aloqa": 1 day, 10:00)

Revision ID: 0021
Revises: 0020
Create Date: 2026-12-17 14:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0021"
down_revision: str | None = "0020"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None

PATTERNS = ("qayta aloqa", "обратная связь", "follow up", "follow-up")


def upgrade() -> None:
    with op.batch_alter_table("pipeline_stages") as batch_op:
        batch_op.add_column(sa.Column("remind_days", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("remind_time", sa.String(5), nullable=True))
    client_pipelines = sa.select(sa.column("id")).select_from(sa.table("pipelines")).where(sa.column("kind") == "clients")
    stages = sa.table("pipeline_stages", sa.column("pipeline_id", sa.String), sa.column("name", sa.String),
                      sa.column("remind_days", sa.Integer), sa.column("remind_time", sa.String))
    named = sa.or_(*(sa.func.lower(stages.c.name).like(f"%{p}%") for p in PATTERNS))
    op.execute(stages.update().where(stages.c.pipeline_id.in_(client_pipelines), named).values(remind_days=1, remind_time="10:00"))


def downgrade() -> None:
    with op.batch_alter_table("pipeline_stages") as batch_op:
        batch_op.drop_column("remind_time")
        batch_op.drop_column("remind_days")
