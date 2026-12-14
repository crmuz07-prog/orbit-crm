"""Phones are stored in one canonical form (068): typed, imported and already stored numbers alike."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.db import make_engine
from app.core.migrate import alembic_config, migrate
from app.core.phones import normalize_phone
from tests.conftest import Headers


@pytest.mark.parametrize(("raw", "stored"), [
    ("90 123-45-67", "+998901234567"), ("998901234567", "+998901234567"), ("+998 (90) 123 45 67", "+998901234567"),
    ("+7 912 345 67 89", "+79123456789"), ("12345", None), ("", None), (None, None), ("1" * 16, None),
])
def test_normalize_phone(raw: str | None, stored: str | None) -> None:
    assert normalize_phone(raw) == stored


def test_contact_api_stores_canonical_phones_and_refuses_junk(client: TestClient, auth: Headers) -> None:
    created = client.post("/api/contacts", headers=auth, json={"first_name": "Ali", "phone": "90 123 45 67"}).json()
    assert created["phone"] == "+998901234567"
    assert client.patch(f"/api/contacts/{created['id']}", headers=auth, json={"phone": "abc12"}).status_code == 422
    assert client.patch(f"/api/contacts/{created['id']}", headers=auth, json={"phone": " "}).json()["phone"] is None


def test_migration_normalises_stored_phones(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from alembic import command

    engine = make_engine(f"sqlite:///{tmp_path / 'old.db'}")
    config = alembic_config()
    stamp = "'2026-01-01'"
    with engine.begin() as c:
        config.attributes["connection"] = c
        command.upgrade(config, "0015")
        c.execute(text(f"INSERT INTO workspaces (id, name, is_demo, created_at, updated_at) VALUES ('w', 'W', 0, {stamp}, {stamp})"))
        for cid, phone in (("a", "90 123 45 67"), ("b", "+998903462314"), ("c", "123")):
            c.execute(text(f"INSERT INTO contacts (id, workspace_id, first_name, last_name, phone, created_at, updated_at) "
                           f"VALUES ('{cid}', 'w', '{cid}', '', '{phone}', {stamp}, {stamp})"))
    migrate(engine)
    with engine.connect() as c:
        phones = dict(c.execute(text("SELECT id, phone FROM contacts")).fetchall())
    assert phones == {"a": "+998901234567", "b": "+998903462314", "c": "123"}
