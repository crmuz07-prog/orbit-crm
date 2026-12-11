"""client funnel on companies (stage moves from contacts to their company)

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-11 12:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0014"
down_revision: str | None = "0013"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("companies") as batch_op:
        batch_op.add_column(sa.Column("stage_id", sa.String(36), nullable=True))
        batch_op.create_index("ix_companies_stage_id", ["stage_id"])
        batch_op.create_foreign_key("fk_companies_stage_id", "pipeline_stages", ["stage_id"], ["id"], ondelete="SET NULL")

    # Each company takes the most advanced stage among its people (highest position); people without a company were
    # not clients yet and simply lose theirs.
    conn = op.get_bind()
    rows = conn.execute(sa.text(
        "SELECT c.company_id, c.stage_id, s.position FROM contacts c JOIN pipeline_stages s ON s.id = c.stage_id "
        "WHERE c.company_id IS NOT NULL")).fetchall()
    best: dict[str, tuple[int, str]] = {}
    for company_id, stage_id, position in rows:
        if company_id not in best or position > best[company_id][0]:
            best[company_id] = (position, stage_id)
    for company_id, (_, stage_id) in best.items():
        conn.execute(sa.text("UPDATE companies SET stage_id = :s WHERE id = :c"), {"s": stage_id, "c": company_id})

    with op.batch_alter_table("contacts") as batch_op:
        batch_op.drop_constraint("fk_contacts_stage_id", type_="foreignkey")
        batch_op.drop_index("ix_contacts_stage_id")
        batch_op.drop_column("stage_id")


def downgrade() -> None:
    with op.batch_alter_table("contacts") as batch_op:
        batch_op.add_column(sa.Column("stage_id", sa.String(36), nullable=True))
        batch_op.create_index("ix_contacts_stage_id", ["stage_id"])
        batch_op.create_foreign_key("fk_contacts_stage_id", "pipeline_stages", ["stage_id"], ["id"], ondelete="SET NULL")
    conn = op.get_bind()
    conn.execute(sa.text("UPDATE contacts SET stage_id = (SELECT stage_id FROM companies WHERE companies.id = contacts.company_id)"))
    with op.batch_alter_table("companies") as batch_op:
        batch_op.drop_constraint("fk_companies_stage_id", type_="foreignkey")
        batch_op.drop_index("ix_companies_stage_id")
        batch_op.drop_column("stage_id")
