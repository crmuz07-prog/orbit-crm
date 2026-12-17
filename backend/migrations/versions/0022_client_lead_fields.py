"""Client cards as leads: lost_reasons.kind (+ the 9 client reasons), companies.lead_status / reject_reason / custom

Revision ID: 0022
Revises: 0021
Create Date: 2026-12-17 18:00:00
"""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision: str = "0022"
down_revision: str | None = "0021"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None

# Paket Makon's list (their Google Sheets "Rad etish sababi"); editable in Settings afterwards.
CLIENT_REASONS = (
    "Narx qimmat / arzonroq topdi", "Boshqa yetkazib beruvchidan oladi", "Bosmasiz paket kerak", "Boshqa turdagi mahsulot kerak",
    "Hajm kichik / minimal buyurtma", "Fikridan qaytdi / keyinga qoldirdi", "Telefonga javob bermadi", "Test lid / takroriy lid", "Boshqa sabab",
)


def upgrade() -> None:
    with op.batch_alter_table("lost_reasons") as batch_op:
        batch_op.add_column(sa.Column("kind", sa.String(20), nullable=False, server_default="deals"))
    with op.batch_alter_table("companies") as batch_op:
        batch_op.add_column(sa.Column("lead_status", sa.String(10), nullable=True))
        batch_op.add_column(sa.Column("reject_reason", sa.String(120), nullable=True))
        batch_op.add_column(sa.Column("custom", sa.JSON(), nullable=False, server_default="{}"))
    conn = op.get_bind()
    reasons = sa.table("lost_reasons", sa.column("id", sa.String), sa.column("workspace_id", sa.String), sa.column("name", sa.String),
                       sa.column("position", sa.Integer), sa.column("kind", sa.String),
                       sa.column("created_at", sa.DateTime), sa.column("updated_at", sa.DateTime))
    now = datetime.now(UTC).replace(tzinfo=None)
    for (workspace_id,) in conn.execute(sa.text("SELECT id FROM workspaces")).all():
        conn.execute(reasons.insert(), [{"id": str(uuid.uuid4()), "workspace_id": workspace_id, "name": name, "position": i, "kind": "clients",
                                         "created_at": now, "updated_at": now} for i, name in enumerate(CLIENT_REASONS)])


def downgrade() -> None:
    op.execute("DELETE FROM lost_reasons WHERE kind = 'clients'")
    with op.batch_alter_table("companies") as batch_op:
        batch_op.drop_column("custom")
        batch_op.drop_column("reject_reason")
        batch_op.drop_column("lead_status")
    with op.batch_alter_table("lost_reasons") as batch_op:
        batch_op.drop_column("kind")
