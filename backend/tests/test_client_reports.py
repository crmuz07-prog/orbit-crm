"""Client lead reports, checked with the spec's own sample: 45 Sifatsiz leads by rejection reason (section 4)."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from tests.conftest import Headers
from tests.test_client_lost_reason import client_stages

REASONS = ["Narx qimmat / arzonroq topdi", "Boshqa yetkazib beruvchidan oladi", "Bosmasiz paket kerak", "Boshqa turdagi mahsulot kerak",
           "Hajm kichik / minimal buyurtma", "Fikridan qaytdi / keyinga qoldirdi", "Telefonga javob bermadi", "Test lid / takroriy lid", "Boshqa sabab"]
SAMPLE = {"Hajm kichik / minimal buyurtma": 11, "Narx qimmat / arzonroq topdi": 9, "Fikridan qaytdi / keyinga qoldirdi": 7, "Boshqa sabab": 6,
          "Boshqa turdagi mahsulot kerak": 5, "Telefonga javob bermadi": 3, "Bosmasiz paket kerak": 2, None: 2}


def report(client: TestClient, auth: Headers) -> dict:
    pipeline = client.get("/api/pipelines?kind=clients", headers=auth).json()[0]["id"]
    return client.get("/api/reports/clients", headers=auth, params={"pipeline_id": pipeline}).json()


def rows(data: dict, key: str) -> dict:
    table = next(t for t in data["tables"] if t["key"] == key)
    return {r["label"] or r["code"]: r["total"] for r in table["rows"]}


def test_rejection_reasons_match_the_sheet_and_the_status_total(client: TestClient, auth: Headers) -> None:
    for i, name in enumerate(REASONS):
        client.post("/api/lost-reasons", headers=auth, json={"name": name, "position": i, "kind": "clients"})
    n = 0
    for reason, count in SAMPLE.items():
        for _ in range(count):
            n += 1
            client.post("/api/companies", headers=auth, json={"name": f"Lead {n}", "lead_status": "bad", "reject_reason": reason})
    for i in range(3):
        client.post("/api/companies", headers=auth, json={"name": f"Good {i}", "lead_status": "good"})
    client.post("/api/companies", headers=auth, json={"name": "Unrated"})
    data = report(client, auth)
    reasons = rows(data, "reasons")
    assert [reasons[r] for r in REASONS] == [9, 0, 2, 5, 11, 7, 3, 0, 6] and reasons["none"] == 2 and reasons["total"] == 45
    assert rows(data, "status") == {"good": 3, "bad": 45, "unset": 1, "total": 49}
    assert data["kpis"]["bad"] == 45 and sum(1 for lead in data["leads"] if lead["reason_missing"]) == 2


def test_stages_contacts_and_list_fields(client: TestClient, auth: Headers) -> None:
    stages = client_stages(client, auth)
    volume = client.post("/api/custom-fields", headers=auth, json={"entity": "company", "label": "Hajmi", "type": "select",
                                                                    "options": ["0–50 kg", "100–500 kg"], "warn_options": ["0–50 kg"]}).json()
    late = client.post("/api/companies", headers=auth, json={"name": "Late", "stage_id": stages[1]["id"], "custom": {volume["key"]: "0–50 kg"}}).json()
    soon = client.post("/api/companies", headers=auth, json={"name": "Soon", "stage_id": stages[1]["id"], "custom": {volume["key"]: "100–500 kg"}}).json()
    client.post("/api/companies", headers=auth, json={"name": "Fresh"})
    now = datetime.now(UTC)
    client.post("/api/activities", headers=auth, json={"type": "task", "subject": "Call", "company_id": late["id"], "due_at": (now - timedelta(days=2)).isoformat()})
    client.post("/api/activities", headers=auth, json={"type": "task", "subject": "Call", "company_id": soon["id"], "due_at": now.isoformat()})
    data = report(client, auth)
    by_stage = rows(data, "stages")
    assert by_stage[stages[0]["name"]] == 1 and by_stage[stages[1]["name"]] == 2 and by_stage["total"] == 3
    assert by_stage["overdue"] == 1 and by_stage["today"] == 1
    assert rows(data, f"custom:{volume['key']}") == {"0–50 kg": 1, "100–500 kg": 1, "none": 1, "total": 3, "warned": 1}
    lead = next(item for item in data["leads"] if item["name"] == "Late")
    assert lead["overdue"] and lead["next_contact"] and lead["number"] >= 1
    assert data["managers"][0]["name"] == "Sam Rep"
