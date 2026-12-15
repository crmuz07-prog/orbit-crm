"""Telegram bot controls: filters, where leads land, round robin, on/off and the settings API."""

from collections.abc import Callable

from fastapi.testclient import TestClient

from tests.conftest import Headers

URL, SETTINGS = "/api/instagram/bot-leads", "/api/telegram/settings"


def bot(client: TestClient, auth: Headers) -> Headers:
    return {"Authorization": f"Bearer {client.get(SETTINGS, headers=auth).json()['bot_token']}"}


def lead(n: int, **fields: object) -> dict:
    return {"external_id": f"tg:-5:{n}", "instagram_username": f"user{n}", "phone": f"90 000 00 {n:02d}", "ad": "Inomarka hayda",
            "tags": ["ПАКЕТЫ", "ПЛЕНКА"], "time": "2026-12-14T11:00:00+05:00", **fields}


def send(client: TestClient, auth: Headers, n: int, **fields: object) -> dict:
    return client.post(URL, headers=bot(client, auth), json=lead(n, **fields)).json()


def test_filters_skip_and_count(client: TestClient, auth: Headers) -> None:
    client.patch(SETTINGS, headers=auth, json={"filter_tags": ["пакеты"], "filter_ad": "inomarka", "require_phone": True,
                                               "since": "2026-12-14T10:00:00"})
    assert send(client, auth, 1)["created"] is True
    assert send(client, auth, 2, tags=["УПАКОВКА"])["skipped"] == "tags"
    assert send(client, auth, 3, ad="boshqa")["skipped"] == "ad"
    assert send(client, auth, 4, phone=None)["skipped"] == "phone"
    assert send(client, auth, 5, time="2026-12-14T09:59:00+05:00")["skipped"] == "since"
    assert client.get(SETTINGS, headers=auth).json()["skipped"] == 4


def test_switched_off_takes_nothing(client: TestClient, auth: Headers) -> None:
    client.patch(SETTINGS, headers=auth, json={"enabled": False})
    assert send(client, auth, 1) == {"id": None, "created": False, "skipped": "disabled"}
    client.patch(SETTINGS, headers=auth, json={"enabled": True})
    assert send(client, auth, 1)["created"] is True


def test_own_stage_and_round_robin(client: TestClient, auth: Headers, add_member: Callable[..., Headers]) -> None:
    add_member("ali@acme.com")
    add_member("vali@acme.com")
    members = {m["email"]: m["user_id"] for m in client.get("/api/team", headers=auth).json()["members"]}
    stage = client.get("/api/stages", headers=auth).json()[1]["id"]
    rotation = [members["ali@acme.com"], members["vali@acme.com"]]
    client.patch(SETTINGS, headers=auth, json={"stage_id": stage, "rotation_user_ids": rotation})
    deals = [client.get(f"/api/deals/{send(client, auth, n)['id']}", headers=auth).json() for n in (1, 2, 3)]
    assert [d["owner_id"] for d in deals] == [rotation[0], rotation[1], rotation[0]] and {d["stage_id"] for d in deals} == {stage}


def test_settings_are_admin_only_and_scoped(client: TestClient, auth: Headers, add_member: Callable[..., Headers]) -> None:
    member = add_member("rep2@acme.com")
    assert client.get(SETTINGS, headers=member).status_code == 403
    assert client.patch(SETTINGS, headers=auth, json={"rotation_user_ids": ["not-a-member"]}).status_code == 403
    body = client.get(SETTINGS, headers=auth).json()
    assert body["enabled"] is True and body["server_ready"] is False and body["connected"] is False
