"""Telegram lead bot (Convers) → /api/instagram/bot-leads in deal mode: contact, lead and deal, without duplicates."""

from fastapi.testclient import TestClient

from tests.conftest import Headers
from tests.test_telegram_rules import deal_mode

URL = "/api/instagram/bot-leads"


def bot(client: TestClient, auth: Headers) -> Headers:
    deal_mode(client, auth)
    token = client.get("/api/instagram", headers=auth).json()["bot_token"]
    return {"Authorization": f"Bearer {token}"}


def lead(external_id: str, **fields: object) -> dict:
    return {"external_id": external_id, "instagram_username": "mira.nda", "phone": "99 213 66 88",
            "comment": "20x25 paket narxini so'radi", "ad": "inomarka", "tags": ["ПАКЕТЫ"], "time": "2026-12-14T11:01:00+05:00", **fields}


def contacts_named(client: TestClient, auth: Headers, username: str) -> list[dict]:
    return [c for c in client.get("/api/contacts", headers=auth).json() if c.get("instagram_username") == username]


def test_a_bot_lead_becomes_contact_deal_and_note(client: TestClient, auth: Headers) -> None:
    out = client.post(URL, headers=bot(client, auth), json=lead("tg:-100:1")).json()
    assert out["created"] is True
    (contact,) = contacts_named(client, auth, "mira.nda")
    assert contact["phone"] == "+998992136688" and contact["first_name"] == "@mira.nda"
    deal = client.get(f"/api/deals/{out['id']}", headers=auth).json()
    assert deal["contact_id"] == contact["id"] and deal["source"] == "Instagram"
    notes = [a for a in client.get("/api/activities", headers=auth).json() if a["deal_id"] == out["id"] and a["type"] == "note"]
    assert "paket" in notes[0]["body"] and "Reklama: inomarka" in notes[0]["body"]


def test_a_resent_message_changes_nothing(client: TestClient, auth: Headers) -> None:
    headers = bot(client, auth)
    first = client.post(URL, headers=headers, json=lead("tg:-100:2")).json()
    again = client.post(URL, headers=headers, json=lead("tg:-100:2")).json()
    assert again == {"id": first["id"], "created": False, "skipped": None}
    assert len(contacts_named(client, auth, "mira.nda")) == 1


def test_a_repeat_enquiry_joins_the_open_deal(client: TestClient, auth: Headers) -> None:
    headers = bot(client, auth)
    first = client.post(URL, headers=headers, json=lead("tg:-100:3")).json()
    by_username = client.post(URL, headers=headers, json=lead("tg:-100:4", phone=None, instagram_username="@MIRA.NDA")).json()
    by_phone = client.post(URL, headers=headers, json=lead("tg:-100:5", instagram_username="other")).json()
    assert by_username["created"] and by_username["id"] == first["id"] == by_phone["id"]
    assert len(contacts_named(client, auth, "mira.nda")) == 1


def test_the_bot_needs_the_workspace_token(client: TestClient, auth: Headers) -> None:
    assert client.post(URL, json=lead("tg:1")).status_code == 401
    assert client.post(URL, headers={"Authorization": "Bearer nope"}, json=lead("tg:1")).status_code == 404
    old = bot(client, auth)
    client.post("/api/instagram/rotate", headers=auth)
    assert client.post(URL, headers=old, json=lead("tg:1")).status_code == 404
    assert client.post(URL, headers=bot(client, auth), json=lead("tg:1")).status_code == 200


def test_a_caller_contact_gets_its_real_name(client: TestClient, auth: Headers) -> None:
    caller = client.post("/api/contacts", headers=auth, json={"first_name": "+998901112233", "phone": "+998901112233"}).json()
    client.post(URL, headers=bot(client, auth), json=lead("tg:-100:9", phone="901112233", name="Test Mijoz", instagram_username="tp"))
    after = client.get(f"/api/contacts/{caller['id']}", headers=auth).json()
    assert (after["first_name"], after["last_name"], after["instagram_username"]) == ("Test", "Mijoz", "tp")
