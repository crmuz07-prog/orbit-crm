"""Client cards as leads: lead status, rejection reason, client custom fields, the 9 client reasons (0022)."""

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.db import make_engine
from tests.conftest import Headers


def test_company_lead_fields_and_client_custom_values(client: TestClient, auth: Headers) -> None:
    volume = client.post("/api/custom-fields", headers=auth, json={"entity": "company", "label": "Hajmi", "type": "select",
                                                                    "options": ["0–50 kg", "100–500 kg"], "warn_options": ["0–50 kg"]}).json()
    kinds = client.post("/api/custom-fields", headers=auth, json={"entity": "company", "label": "Paket turi", "type": "multiselect",
                                                                   "options": ["Mayka", "Reyter"]}).json()
    deal_field = client.post("/api/custom-fields", headers=auth, json={"label": "Deal only", "type": "text"}).json()
    assert (volume["entity"], deal_field["entity"]) == ("company", "deal")
    body = {"name": "Volidam", "lead_status": "bad", "reject_reason": "Narx qimmat / arzonroq topdi",
            "custom": {volume["key"]: "0–50 kg", kinds["key"]: "Mayka, Reyter", deal_field["key"]: "x", "unknown": 1}}
    company = client.post("/api/companies", headers=auth, json=body).json()
    assert company["custom"] == {volume["key"]: "0–50 kg", kinds["key"]: ["Mayka", "Reyter"]}
    assert (company["lead_status"], company["reject_reason"]) == ("bad", "Narx qimmat / arzonroq topdi")
    assert client.patch(f"/api/companies/{company['id']}", headers=auth, json={"lead_status": "maybe"}).status_code == 422


def test_reasons_have_a_kind(client: TestClient, auth: Headers) -> None:
    client.post("/api/lost-reasons", headers=auth, json={"name": "Hajm kichik", "kind": "clients"})
    client.post("/api/lost-reasons", headers=auth, json={"name": "Budget"})
    assert {(r["name"], r["kind"]) for r in client.get("/api/lost-reasons", headers=auth).json()} >= {("Hajm kichik", "clients"), ("Budget", "deals")}


def test_migration_gives_every_workspace_the_nine_client_reasons(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from alembic import command

    from app.core.migrate import alembic_config, migrate

    engine = make_engine(f"sqlite:///{tmp_path / 'r.db'}")
    config = alembic_config()
    with engine.begin() as conn:
        config.attributes["connection"] = conn
        command.upgrade(config, "0021")
        conn.execute(text("INSERT INTO workspaces (id, name, is_demo, created_at, updated_at) VALUES ('w', 'Paket Makon', 0, '2026-01-01', '2026-01-01')"))
        conn.execute(text("INSERT INTO lost_reasons (id, workspace_id, name, position, created_at, updated_at) VALUES ('r', 'w', 'Budget', 0, '2026-01-01', '2026-01-01')"))
    migrate(engine)
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT name, kind FROM lost_reasons ORDER BY kind, position")).all()
    assert rows[0] == ("Narx qimmat / arzonroq topdi", "clients") and rows[8] == ("Boshqa sabab", "clients") and rows[9] == ("Budget", "deals")
