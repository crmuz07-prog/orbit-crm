"""Deleting what the bot imported (untouched client cards only) and the companies' Telegram / Instagram handles."""

from collections.abc import Callable

from fastapi.testclient import TestClient

from tests.conftest import Headers
from tests.test_telegram_rules import send, stage_of

PURGE = "/api/telegram/purge"


def card_of(client: TestClient, auth: Headers, contact_id: str) -> str:
    return client.get(f"/api/contacts/{contact_id}", headers=auth).json()["company_id"]


def test_purge_counts_then_deletes_only_untouched_bot_cards(client: TestClient, auth: Headers) -> None:
    new = stage_of(client, auth, "clients")
    plain, with_deal, noted, moved = (send(client, auth, n)["id"] for n in (1, 2, 3, 4))
    client.post("/api/deals", headers=auth, json={"title": "Real", "stage_id": stage_of(client, auth, "deals"), "contact_id": with_deal})
    client.post("/api/activities", headers=auth, json={"type": "note", "subject": "Called", "contact_id": noted})
    client.patch(f"/api/companies/{card_of(client, auth, moved)}", headers=auth, json={"stage_id": stage_of(client, auth, "clients", 2)})
    manual = client.post("/api/companies", headers=auth, json={"name": "Manual", "stage_id": new}).json()["id"]

    assert client.get(PURGE, headers=auth, params={"stage_id": new}).json() == {"count": 1}
    gone = card_of(client, auth, plain)
    assert client.post(PURGE, headers=auth, json={"stage_id": new}).json() == {"count": 1}
    assert client.get(f"/api/companies/{gone}", headers=auth).status_code == 404
    assert client.get(f"/api/contacts/{plain}", headers=auth).status_code == 404
    for kept in (with_deal, noted, moved):
        assert client.get(f"/api/contacts/{kept}", headers=auth).status_code == 200
    assert client.get(f"/api/companies/{manual}", headers=auth).status_code == 200


def test_purge_is_for_admins(client: TestClient, auth: Headers, add_member: Callable[..., Headers]) -> None:
    member = add_member("rep3@acme.com")
    assert client.post(PURGE, headers=member, json={"stage_id": stage_of(client, auth, "clients")}).status_code == 403


def test_company_socials_are_handles_and_the_bot_fills_them(client: TestClient, auth: Headers) -> None:
    body = {"name": "Volidam Shop", "telegram": "https://t.me/volidam_shop", "instagram": "@volidam.shop"}
    company = client.post("/api/companies", headers=auth, json=body).json()
    assert (company["telegram"], company["instagram"]) == ("volidam_shop", "volidam.shop")
    assert client.patch(f"/api/companies/{company['id']}", headers=auth, json={"telegram": "not a handle!"}).status_code == 422
    card = client.get(f"/api/companies/{card_of(client, auth, send(client, auth, 7, telegram_username='tg_user')['id'])}", headers=auth).json()
    assert (card["instagram"], card["telegram"]) == ("user7", "tg_user")
