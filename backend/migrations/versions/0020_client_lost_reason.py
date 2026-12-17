"""companies.lost_reason; client stages like "Mos emas" / "Ishlamay qo'ygan mijozlar" become reason (lost) stages

Revision ID: 0020
Revises: 0019
Create Date: 2026-12-17 10:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0020"
down_revision: str | None = "0019"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None

# Lower-cased name fragments of client stages that mean "not a fit" or "stopped working with us".
PATTERNS = ("mos emas", "not a fit", "ishlamay", "не подходит")


def upgrade() -> None:
    with op.batch_alter_table("companies") as batch_op:
        batch_op.add_column(sa.Column("lost_reason", sa.Text(), nullable=True))
    client_pipelines = sa.select(sa.column("id")).select_from(sa.table("pipelines")).where(sa.column("kind") == "clients")
    stages = sa.table("pipeline_stages", sa.column("pipeline_id", sa.String), sa.column("name", sa.String), sa.column("is_lost", sa.Boolean))
    named = sa.or_(*(sa.func.lower(stages.c.name).like(f"%{p}%") for p in PATTERNS))
    op.execute(stages.update().where(stages.c.pipeline_id.in_(client_pipelines), named).values(is_lost=True))


def downgrade() -> None:
    with op.batch_alter_table("companies") as batch_op:
        batch_op.drop_column("lost_reason")
