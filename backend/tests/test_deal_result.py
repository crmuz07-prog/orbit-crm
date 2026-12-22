"""Deal size / thickness and stages that ask for the final weight and amount (0023)."""

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.db import make_engine
from tests.conftest import Headers


def test_size_thickness_and_a_result_stage(client: TestClient, auth: Headers) -> None:
    stage = client.get("/api/stages", headers=auth).json()[0]
    deal = client.post("/api/deals", headers=auth, json={"title": "Reyter", "stage_id": stage["id"], "size": "40x50", "thickness": "ikki qavatli 12 mikron",
                                                         "volume_kg": 100, "price_per_kg": 38000, "amount": 3_800_000}).json()
    assert (deal["size"], deal["thickness"]) == ("40x50", "ikki qavatli 12 mikron")
    marked = client.patch(f"/api/stages/{stage['id']}", headers=auth, json={"asks_result": True}).json()
    assert marked["asks_result"] is True
    final = client.patch(f"/api/deals/{deal['id']}", headers=auth, json={"volume_kg": 104, "amount": 3_952_000}).json()
    assert (final["volume_kg"], final["amount"]) == (104, 3_952_000)
    assert client.patch(f"/api/deals/{deal['id']}", headers=auth, json={"size": "x" * 61}).status_code == 422


def test_migration_marks_100_percent_deal_stages(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from alembic import command

    from app.core.migrate import alembic_config, migrate

    engine = make_engine(f"sqlite:///{tmp_path / 'p.db'}")
    config = alembic_config()
    with engine.begin() as conn:
        config.attributes["connection"] = conn
        command.upgrade(config, "0022")
        conn.execute(text("INSERT INTO workspaces (id, name, is_demo, created_at, updated_at) VALUES ('w', 'W', 0, '2026-01-01', '2026-01-01')"))
        conn.execute(text("INSERT INTO pipelines (id, workspace_id, name, position, is_default, kind, created_at, updated_at) VALUES "
                          "('d', 'w', 'Buyurtmalar', 0, 1, 'deals', '2026-01-01', '2026-01-01'), ('c', 'w', 'Mijozlar', 0, 1, 'clients', '2026-01-01', '2026-01-01')"))
        for sid, pid, name in (("a", "d", "50% TOLOV QILDI"), ("b", "d", "100% TOLOV QILDI. TOVAR OMBORDA"), ("x", "c", "100% mijoz")):
            conn.execute(text("INSERT INTO pipeline_stages (id, workspace_id, pipeline_id, name, position, probability, is_won, is_lost, color, created_at, updated_at) "
                              f"VALUES ('{sid}', 'w', '{pid}', '{name}', 0, 0, 0, 0, 'slate', '2026-01-01', '2026-01-01')"))
    migrate(engine)
    with engine.connect() as conn:
        assert dict(conn.execute(text("SELECT id, asks_result FROM pipeline_stages")).all()) == {"a": 0, "b": 1, "x": 0}
