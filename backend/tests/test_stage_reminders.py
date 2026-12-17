"""Stage-entry follow-ups: "Qayta aloqa" reminds the next day at 10:00 (Uzbekistan time)."""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from tests.conftest import Headers
from tests.test_client_lost_reason import client_stages
from tests.test_telegram_rules import send

LOCAL = ZoneInfo("Asia/Tashkent")


def follow_ups(client: TestClient, auth: Headers, company_id: str) -> list[dict]:
    return [a for a in client.get("/api/activities", headers=auth).json() if a["company_id"] == company_id and a["type"] == "task"]


def callback_stage(client: TestClient, auth: Headers) -> dict:
    stage = client_stages(client, auth)[1]
    return client.patch(f"/api/stages/{stage['id']}", headers=auth, json={"remind_days": 1, "remind_time": "10:00"}).json()


def test_entering_the_stage_creates_a_next_day_10am_task(client: TestClient, auth: Headers) -> None:
    stage = callback_stage(client, auth)
    company = client.post("/api/companies", headers=auth, json={"name": "Volidam Shop"}).json()
    client.post("/api/contacts", headers=auth, json={"first_name": "Marhabo", "company_id": company["id"]})
    assert follow_ups(client, auth, company["id"]) == []
    client.patch(f"/api/companies/{company['id']}", headers=auth, json={"stage_id": stage["id"]})
    (task,) = follow_ups(client, auth, company["id"])
    expected = datetime.combine(datetime.now(LOCAL).date() + timedelta(days=1), datetime.min.time().replace(hour=10), LOCAL)
    assert datetime.fromisoformat(task["remind_at"]) == expected.astimezone(UTC) == datetime.fromisoformat(task["due_at"])
    assert task["subject"] == f"{stage['name']} — Volidam Shop" and task["contact_id"] and not task["done"]
    client.patch(f"/api/companies/{company['id']}", headers=auth, json={"stage_id": client_stages(client, auth)[2]["id"]})
    assert len(follow_ups(client, auth, company["id"])) == 1  # other stages add nothing


def test_a_bot_lead_landing_there_gets_the_reminder_too(client: TestClient, auth: Headers) -> None:
    stage = callback_stage(client, auth)
    client.patch("/api/telegram/settings", headers=auth, json={"stage_id": stage["id"]})
    contact = client.get(f"/api/contacts/{send(client, auth, 1)['id']}", headers=auth).json()
    (task,) = follow_ups(client, auth, contact["company_id"])
    assert task["contact_id"] == contact["id"]


def test_a_reminder_needs_a_valid_time(client: TestClient, auth: Headers) -> None:
    stage = client_stages(client, auth)[1]
    assert client.patch(f"/api/stages/{stage['id']}", headers=auth, json={"remind_days": 1, "remind_time": "25:00"}).status_code == 422
