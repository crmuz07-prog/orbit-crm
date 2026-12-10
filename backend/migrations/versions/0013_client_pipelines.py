"""client pipelines (Clients board managed like deal pipelines)

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-10 18:00:00
"""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

import app.core.db

revision: str = "0013"
down_revision: str | None = "0012"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None

# Same as services/onboarding.CLIENT_STAGES; 061's funnel stages map onto them one to one.
STAGES = [("New", "blue"), ("Contacted", "violet"), ("Interested", "amber"), ("Opportunity", "orange"),
          ("Customer", "emerald"), ("Repeat customer", "emerald"), ("Not a fit", "slate")]


def _stamps() -> tuple[sa.ColumnClause[object], ...]:
    return sa.column("created_at", app.core.db.UTCDateTime), sa.column("updated_at", app.core.db.UTCDateTime)


PIPELINES = sa.table("pipelines", sa.column("id", sa.String), sa.column("workspace_id", sa.String), sa.column("name", sa.String),
                     sa.column("position", sa.Integer), sa.column("is_default", sa.Boolean), sa.column("kind", sa.String), *_stamps())
STAGE_ROWS = sa.table("pipeline_stages", sa.column("id", sa.String), sa.column("workspace_id", sa.String), sa.column("pipeline_id", sa.String),
                      sa.column("name", sa.String), sa.column("position", sa.Integer), sa.column("probability", sa.Integer),
                      sa.column("is_won", sa.Boolean), sa.column("is_lost", sa.Boolean), sa.column("color", sa.String), *_stamps())
MANUAL = {"new": "New", "contacted": "Contacted", "interested": "Interested", "unqualified": "Not a fit"}


def _place(conn: sa.Connection, workspace_id: str, by_name: dict[str, str]) -> None:
    """Every contact lands where the 061 funnel showed it: 2+ won deals, 1 won, an open deal, else its manual status."""
    deals = conn.execute(sa.text(
        "SELECT d.contact_id, s.is_won, s.is_lost FROM deals d JOIN pipeline_stages s ON s.id = d.stage_id "
        "WHERE d.workspace_id = :w AND d.contact_id IS NOT NULL"), {"w": workspace_id}).fetchall()
    won: dict[str, int] = {}
    open_: set[str] = set()
    for contact_id, is_won, is_lost in deals:
        if is_won:
            won[contact_id] = won.get(contact_id, 0) + 1
        elif not is_lost:
            open_.add(contact_id)
    contacts = conn.execute(sa.text("SELECT id, lead_status FROM contacts WHERE workspace_id = :w"), {"w": workspace_id}).fetchall()
    for contact_id, status in contacts:
        n = won.get(contact_id, 0)
        name = "Repeat customer" if n >= 2 else "Customer" if n == 1 else "Opportunity" if contact_id in open_ else MANUAL.get(status or "new", "New")
        conn.execute(sa.text("UPDATE contacts SET stage_id = :s WHERE id = :c"), {"s": by_name[name], "c": contact_id})


def upgrade() -> None:
    with op.batch_alter_table("pipelines") as batch_op:
        batch_op.add_column(sa.Column("kind", sa.String(20), nullable=False, server_default="deals"))
        batch_op.create_index("ix_pipelines_kind", ["kind"])
    with op.batch_alter_table("contacts") as batch_op:
        batch_op.add_column(sa.Column("stage_id", sa.String(36), nullable=True))
        batch_op.create_index("ix_contacts_stage_id", ["stage_id"])
        batch_op.create_foreign_key("fk_contacts_stage_id", "pipeline_stages", ["stage_id"], ["id"], ondelete="SET NULL")

    conn = op.get_bind()
    now = datetime.now(UTC)
    for (workspace_id,) in conn.execute(sa.text("SELECT id FROM workspaces")).fetchall():
        pipeline_id = str(uuid.uuid4())
        stamps = {"created_at": now, "updated_at": now}
        conn.execute(PIPELINES.insert().values(id=pipeline_id, workspace_id=workspace_id, name="Clients", position=0, is_default=True, kind="clients", **stamps))
        by_name = {name: str(uuid.uuid4()) for name, _ in STAGES}
        conn.execute(STAGE_ROWS.insert(), [
            {"id": by_name[name], "workspace_id": workspace_id, "pipeline_id": pipeline_id, "name": name, "position": i, "probability": 0,
             "is_won": False, "is_lost": False, "color": color, **stamps}
            for i, (name, color) in enumerate(STAGES)
        ])
        _place(conn, workspace_id, by_name)

    with op.batch_alter_table("contacts") as batch_op:
        batch_op.drop_column("lead_status")


def downgrade() -> None:
    with op.batch_alter_table("contacts") as batch_op:
        batch_op.add_column(sa.Column("lead_status", sa.String(20), nullable=False, server_default="new"))
        batch_op.drop_constraint("fk_contacts_stage_id", type_="foreignkey")
        batch_op.drop_index("ix_contacts_stage_id")
        batch_op.drop_column("stage_id")
    op.execute("DELETE FROM pipelines WHERE kind = 'clients'")
    with op.batch_alter_table("pipelines") as batch_op:
        batch_op.drop_index("ix_pipelines_kind")
        batch_op.drop_column("kind")
