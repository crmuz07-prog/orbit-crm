"""contact phones stored in one canonical form ("+998901234567")

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-14 15:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.core.phones import normalize_phone

revision: str = "0016"
down_revision: str | None = "0015"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    # Values that cannot be a phone (fewer than 7 digits) are left as typed rather than lost.
    conn = op.get_bind()
    for contact_id, phone in conn.execute(sa.text("SELECT id, phone FROM contacts WHERE phone IS NOT NULL")).fetchall():
        canonical = normalize_phone(phone)
        if canonical and canonical != phone:
            conn.execute(sa.text("UPDATE contacts SET phone = :p WHERE id = :id"), {"p": canonical, "id": contact_id})


def downgrade() -> None:
    """Formatting is not restored: the canonical form is a valid phone for every reader."""
