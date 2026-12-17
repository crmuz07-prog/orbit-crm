"""Reason stages on the Clients board: "Mos emas" / churned clients keep why; moving back clears it."""

from fastapi.testclient import TestClient
from sqlalchemy import inspect, text

from app.core.db import make_engine
from tests.conftest import Headers


def client_stages(client: TestClient, auth: Headers) -> list[dict]:
    pipeline = client.get("/api/pipelines?kind=clients", headers=auth).json()[0]["id"]
    return sorted((s for s in client.get("/api/stages", headers=auth).json() if s["pipeline_id"] == pipeline), key=lambda s: s["position"])


def test_mos_emas_is_a_reason_stage_and_the_reason_follows_the_stage(client: TestClient, auth: Headers) -> None:
    stages = client_stages(client, auth)
    lost = next(s for s in stages if s["name"] == "Mos emas")
    assert lost["is_lost"] and not any(s["is_lost"] for s in stages if s["id"] != lost["id"])
    company = client.post("/api/companies", headers=auth, json={"name": "Narxga koʻnmadi"}).json()
    moved = client.patch(f"/api/companies/{company['id']}", headers=auth, json={"stage_id": lost["id"], "lost_reason": "Narx juda baland"}).json()
    assert moved["lost_reason"] == "Narx juda baland"
    back = client.patch(f"/api/companies/{company['id']}", headers=auth, json={"stage_id": stages[0]["id"]}).json()
    assert back["lost_reason"] is None


def test_a_client_reason_stage_is_optional(client: TestClient, auth: Headers) -> None:
    lost = next(s for s in client_stages(client, auth) if s["is_lost"])
    assert client.patch(f"/api/stages/{lost['id']}", headers=auth, json={"is_lost": False}).status_code == 200
    churned = client.post("/api/stages", headers=auth, json={"pipeline_id": lost["pipeline_id"], "name": "Ishlamay qoʻygan", "is_lost": True}).json()
    assert client.delete(f"/api/stages/{churned['id']}", headers=auth).status_code == 204


def test_migration_marks_not_a_fit_and_churned_client_stages(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from alembic import command

    from app.core.migrate import alembic_config, migrate

    engine = make_engine(f"sqlite:///{tmp_path / 'm.db'}")
    config = alembic_config()
    with engine.begin() as conn:
        config.attributes["connection"] = conn
        command.upgrade(config, "0019")
        conn.execute(text("INSERT INTO workspaces (id, name, is_demo, created_at, updated_at) VALUES ('w', 'W', 0, '2026-01-01', '2026-01-01')"))
        conn.execute(text("INSERT INTO pipelines (id, workspace_id, name, position, is_default, kind, created_at, updated_at) VALUES "
                          "('c', 'w', 'Mijozlar', 0, 1, 'clients', '2026-01-01', '2026-01-01'), ('d', 'w', 'Savdo', 0, 1, 'deals', '2026-01-01', '2026-01-01')"))
        for sid, pid, name in (("s1", "c", "Mos emas"), ("s2", "c", "Ishlamay qoʻygan mijozlar"), ("s3", "c", "Yangi"), ("s4", "d", "Mos emas"), ("s5", "c", "Qayta aloqa")):
            conn.execute(text("INSERT INTO pipeline_stages (id, workspace_id, pipeline_id, name, position, probability, is_won, is_lost, color, created_at, updated_at) "
                              f"VALUES ('{sid}', 'w', '{pid}', '{name}', 0, 0, 0, 0, 'slate', '2026-01-01', '2026-01-01')"))
    migrate(engine)
    with engine.connect() as conn:
        marked = dict(conn.execute(text("SELECT id, is_lost FROM pipeline_stages")).all())
        reminders = dict(conn.execute(text("SELECT id, remind_days || ' ' || remind_time FROM pipeline_stages WHERE remind_days IS NOT NULL")).all())
    assert marked == {"s1": 1, "s2": 1, "s3": 0, "s4": 0, "s5": 0}
    assert reminders == {"s5": "1 10:00"}  # 0021: "Qayta aloqa" reminds the next day at 10:00
    assert "lost_reason" in {c["name"] for c in inspect(engine).get_columns("companies")}
