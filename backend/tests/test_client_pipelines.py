from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.db import make_engine
from app.core.migrate import alembic_config, migrate

Headers = dict[str, str]


def _clients(client: TestClient, auth: Headers) -> tuple[dict, list[dict]]:
    pipeline = client.get("/api/pipelines?kind=clients", headers=auth).json()[0]
    stages = sorted((s for s in client.get("/api/stages", headers=auth).json() if s["pipeline_id"] == pipeline["id"]), key=lambda s: s["position"])
    return pipeline, stages


def test_client_pipelines_are_separate_from_deal_pipelines(client: TestClient, auth: Headers) -> None:
    deals = client.get("/api/pipelines", headers=auth).json()
    pipeline, stages = _clients(client, auth)
    assert all(p["kind"] == "deals" for p in deals) and pipeline["kind"] == "clients" and pipeline["is_default"]
    assert [s["name"] for s in stages][:2] == ["Yangi", "Bogʻlanildi"] and not any(s["is_won"] for s in stages)
    assert [s["name"] for s in stages if s["is_lost"]] == ["Mos emas"]  # the reason stage (078)

    created = client.post("/api/pipelines", headers=auth, json={"name": "Wholesale", "kind": "clients"}).json()
    assert created["kind"] == "clients" and len(client.get("/api/pipelines?kind=clients", headers=auth).json()) == 2
    assert len(client.get("/api/pipelines", headers=auth).json()) == len(deals)
    # Making it the default keeps the deal pipeline's default.
    client.patch(f"/api/pipelines/{created['id']}", headers=auth, json={"is_default": True})
    assert any(p["is_default"] for p in client.get("/api/pipelines", headers=auth).json())


def test_stage_kind_is_enforced(client: TestClient, auth: Headers) -> None:
    _, client_stages = _clients(client, auth)
    deal_stage = client.get("/api/stages", headers=auth).json()
    deal_stage = next(s for s in deal_stage if s["pipeline_id"] == client.get("/api/pipelines", headers=auth).json()[0]["id"])
    company = client.post("/api/companies", headers=auth, json={"name": "Ali savdo"}).json()
    assert company["stage_id"] is None
    assert client.patch(f"/api/companies/{company['id']}", headers=auth, json={"stage_id": client_stages[2]["id"]}).json()["stage_id"] == client_stages[2]["id"]
    assert client.patch(f"/api/companies/{company['id']}", headers=auth, json={"stage_id": deal_stage["id"]}).json()["code"] == "stage_kind"
    # People have no funnel of their own.
    assert "stage_id" not in client.post("/api/contacts", headers=auth, json={"first_name": "Ali"}).json()
    bad_deal = client.post("/api/deals", headers=auth, json={"title": "X", "stage_id": client_stages[0]["id"]})
    assert bad_deal.status_code == 400 and bad_deal.json()["code"] == "stage_kind"


def test_deleting_a_client_stage_moves_its_clients(client: TestClient, auth: Headers) -> None:
    pipeline, stages = _clients(client, auth)
    contact = client.post("/api/companies", headers=auth, json={"name": "Ali savdo", "stage_id": stages[1]["id"]}).json()
    assert client.delete(f"/api/pipelines/stages/{stages[1]['id']}", headers=auth).json()["code"] == "stage_has_contacts"
    assert client.delete(f"/api/pipelines/stages/{stages[1]['id']}?move_to={stages[3]['id']}", headers=auth).status_code == 204
    assert client.get(f"/api/companies/{contact['id']}", headers=auth).json()["stage_id"] == stages[3]["id"]

    other = client.post("/api/pipelines", headers=auth, json={"name": "Retail", "kind": "clients"}).json()
    _, other_stages = (other, [s for s in client.get("/api/stages", headers=auth).json() if s["pipeline_id"] == other["id"]])
    client.patch(f"/api/companies/{contact['id']}", headers=auth, json={"stage_id": other_stages[0]["id"]})
    assert client.delete(f"/api/pipelines/{other['id']}", headers=auth).json()["code"] == "pipeline_has_contacts"
    assert client.delete(f"/api/pipelines/{pipeline['id']}", headers=auth).json()["code"] == "default_pipeline"


def test_migration_places_contacts_where_the_funnel_showed_them(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from alembic import command

    engine = make_engine(f"sqlite:///{tmp_path / 'old.db'}")
    config = alembic_config()
    stamp = "'2026-01-01'"
    with engine.begin() as c:
        config.attributes["connection"] = c
        command.upgrade(config, "0012")
        c.execute(text(f"INSERT INTO workspaces (id, name, is_demo, created_at, updated_at) VALUES ('w', 'W', 0, {stamp}, {stamp})"))
        c.execute(text(f"INSERT INTO pipelines (id, workspace_id, name, position, is_default, created_at, updated_at) VALUES ('p', 'w', 'Sales', 0, 1, {stamp}, {stamp})"))
        for sid, won, lost in (("open", 0, 0), ("won", 1, 0)):
            c.execute(text(f"INSERT INTO pipeline_stages (id, workspace_id, pipeline_id, name, position, probability, is_won, is_lost, color, created_at, updated_at) "
                           f"VALUES ('{sid}', 'w', 'p', '{sid}', 0, 0, {won}, {lost}, 'blue', {stamp}, {stamp})"))
        c.execute(text(f"INSERT INTO companies (id, workspace_id, name, lifecycle, created_at, updated_at) VALUES ('co', 'w', 'Co', 'lead', {stamp}, {stamp})"))
        for cid, status, company in (("a", "contacted", "co"), ("b", "new", "co"), ("c", "new", None), ("d", "unqualified", None)):
            c.execute(text(f"INSERT INTO contacts (id, workspace_id, company_id, first_name, last_name, lead_status, created_at, updated_at) "
                           f"VALUES ('{cid}', 'w', :co, '{cid}', '', '{status}', {stamp}, {stamp})"), {"co": company})
        for did, cid, sid in (("d1", "b", "open"), ("d2", "c", "won"), ("d3", "c", "won")):
            c.execute(text(f"INSERT INTO deals (id, workspace_id, title, contact_id, stage_id, amount, currency, priority, custom, created_at, updated_at) "
                           f"VALUES ('{did}', 'w', 'T', '{cid}', '{sid}', 0, 'UZS', 'medium', '{{}}', {stamp}, {stamp})"))
    # 0013 places people as 061 showed them (a Contacted, b Opportunity); 0014 gives the company the most advanced one;
    # 0015 stores the built-in names in Uzbek (the team's own "Sales" stays as typed).
    migrate(engine)
    with engine.connect() as c:
        stage = c.execute(text("SELECT s.name FROM companies co JOIN pipeline_stages s ON s.id = co.stage_id")).scalar()
        kinds = dict(c.execute(text("SELECT name, kind FROM pipelines")).fetchall())
        contact_columns = {row[1] for row in c.execute(text("PRAGMA table_info(contacts)"))}
    assert stage == "Potentsial" and "stage_id" not in contact_columns
    assert kinds == {"Sales": "deals", "Mijozlar voronkasi": "clients"}
