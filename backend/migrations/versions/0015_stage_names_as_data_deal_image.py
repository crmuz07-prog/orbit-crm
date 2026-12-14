"""built-in pipeline and stage names stored in Uzbek (no longer translated per viewer); deals.image

Revision ID: 0015
Revises: 0014
Create Date: 2026-12-14 12:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0015"
down_revision: str | None = "0014"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None

# The UI used to translate these English seeds; names are now workspace data, so they get the Uzbek names the
# Uzbek UI showed. Names a team typed itself never match and stay untouched.
PIPELINES = {"Sales pipeline": "Savdo voronkasi", "Clients": "Mijozlar voronkasi"}
STAGES = {
    "deals": {"Lead In": "Yangi lid", "Qualified": "Saralangan", "Discovery / Demo": "Tanishuv / Demo", "Proposal": "Taklif",
              "Negotiation": "Muzokara", "Closed Won": "Yutildi", "Closed Lost": "Yoʻqotildi"},
    "clients": {"New": "Yangi", "Contacted": "Bogʻlanildi", "Interested": "Qiziqdi", "Opportunity": "Potentsial",
                "Customer": "Mijoz", "Repeat customer": "Doimiy mijoz", "Not a fit": "Mos emas"},
}


def _rename(pipelines: dict[str, str], stages: dict[str, dict[str, str]]) -> None:
    conn = op.get_bind()
    for old, new in pipelines.items():
        conn.execute(sa.text("UPDATE pipelines SET name = :new WHERE name = :old"), {"new": new, "old": old})
    for kind, names in stages.items():
        for old, new in names.items():
            conn.execute(sa.text(
                "UPDATE pipeline_stages SET name = :new WHERE name = :old "
                "AND pipeline_id IN (SELECT id FROM pipelines WHERE kind = :kind)"), {"new": new, "old": old, "kind": kind})


def upgrade() -> None:
    with op.batch_alter_table("deals") as batch_op:
        batch_op.add_column(sa.Column("image", sa.Text(), nullable=True))
    _rename(PIPELINES, STAGES)


def downgrade() -> None:
    _rename({v: k for k, v in PIPELINES.items()}, {kind: {v: k for k, v in names.items()} for kind, names in STAGES.items()})
    with op.batch_alter_table("deals") as batch_op:
        batch_op.drop_column("image")
