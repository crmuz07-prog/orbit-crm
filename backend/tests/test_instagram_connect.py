"""Connect with Facebook: OAuth, page pick, the app-wide webhook and its routing between companies."""

import hashlib
import hmac
import json
from collections.abc import Callable
from typing import Any
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.db import utcnow
from app.services import instagram_graph

Headers = dict[str, str]
APP_SECRET = "platform-app-secret"


def page(n: int, ig: bool = True) -> dict[str, Any]:
    return {"id": f"page-{n}", "name": f"Shop {n}", "access_token": f"page-token-{n}",
            **({"instagram_business_account": {"id": f"ig-{n}", "username": f"shop{n}"}} if ig else {})}


@pytest.fixture
def meta(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """The platform app is configured and Meta answers with whatever Pages the test puts in `pages`."""
    state: dict[str, Any] = {"pages": [page(1)], "subscribed": [], "unsubscribed": []}
    settings = get_settings()
    for key, value in {"meta_app_id": "app-1", "meta_app_secret": APP_SECRET, "meta_verify_token": "verify-me"}.items():
        monkeypatch.setattr(settings, key, value)
    monkeypatch.setattr(instagram_graph, "exchange_code", lambda *a: "short-token")
    monkeypatch.setattr(instagram_graph, "long_lived_token", lambda *a: "long-token")
    monkeypatch.setattr(instagram_graph, "list_pages", lambda token: state["pages"])
    monkeypatch.setattr(instagram_graph, "subscribe_page", lambda pid, token: state["subscribed"].append(pid))
    monkeypatch.setattr(instagram_graph, "unsubscribe_page", lambda pid, token: state["unsubscribed"].append(pid))
    monkeypatch.setattr(instagram_graph, "fetch_profile", lambda token, uid: {"name": "Dilshod Aliyev", "username": "dilshod"})
    monkeypatch.setattr(instagram_graph, "fetch_lead", lambda token, lid: None)
    return state


def sign_in_with_facebook(client: TestClient, auth: Headers) -> str:
    """Start → Facebook → callback; returns the result code the browser lands with."""
    url = client.get("/api/instagram/connect/start", headers=auth).json()["url"]
    state = parse_qs(urlparse(url).query)["state"][0]
    landed = client.get("/api/instagram/connect/callback", params={"code": "c", "state": state}, follow_redirects=False)
    return parse_qs(urlparse(landed.headers["location"]).query)["connect"][0]


def deliver(client: TestClient, payload: dict[str, Any], secret: str = APP_SECRET) -> Any:
    body = json.dumps(payload).encode()
    signature = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return client.post("/api/instagram/webhook", content=body, headers={"X-Hub-Signature-256": signature, "Content-Type": "application/json"})


def dm(account: str, sender: str, mid: str) -> dict[str, Any]:
    event = {"sender": {"id": sender}, "recipient": {"id": account}, "timestamp": int(utcnow().timestamp() * 1000), "message": {"mid": mid, "text": "Narxi?"}}
    return {"object": "instagram", "entry": [{"id": account, "messaging": [event]}]}


def test_not_offered_without_the_platform_app(client: TestClient, auth: Headers) -> None:
    assert client.get("/api/instagram", headers=auth).json()["oauth_available"] is False
    assert client.get("/api/instagram/connect/start", headers=auth).json()["code"] == "meta_not_configured"


def test_one_page_connects_and_subscribes(client: TestClient, auth: Headers, meta: dict[str, Any]) -> None:
    assert sign_in_with_facebook(client, auth) == "done"
    settings = client.get("/api/instagram", headers=auth).json()
    assert settings["oauth_available"] and settings["page_name"] == "Shop 1" and settings["ig_username"] == "shop1"
    assert settings["has_access_token"] and "access_token" not in settings
    assert meta["subscribed"] == ["page-1"]


def test_several_pages_are_picked_and_tokens_stay_hidden(client: TestClient, auth: Headers, meta: dict[str, Any]) -> None:
    meta["pages"] = [page(1), page(2), page(3, ig=False)]
    assert sign_in_with_facebook(client, auth) == "pick"
    pending = client.get("/api/instagram", headers=auth).json()["pending_pages"]
    assert [p["id"] for p in pending] == ["page-1", "page-2"] and "token" not in json.dumps(pending)
    chosen = client.post("/api/instagram/connect/choose", headers=auth, json={"page_id": "page-2"}).json()
    assert chosen["page_id"] == "page-2" and chosen["pending_pages"] == []


def test_no_instagram_and_cancel_and_forged_state(client: TestClient, auth: Headers, meta: dict[str, Any]) -> None:
    meta["pages"] = [page(1, ig=False)]
    assert sign_in_with_facebook(client, auth) == "no_pages"
    cancelled = client.get("/api/instagram/connect/callback", params={"error": "access_denied"}, follow_redirects=False)
    assert "connect=cancelled" in cancelled.headers["location"]
    forged = client.get("/api/instagram/connect/callback", params={"code": "c", "state": "x"}, follow_redirects=False)
    assert "connect=invalid_token" in forged.headers["location"]


def test_webhook_routes_each_entry_to_its_company(client: TestClient, register: Callable[[str], Headers], meta: dict[str, Any]) -> None:
    first, second = register("a@shop.uz"), register("b@shop.uz")
    sign_in_with_facebook(client, first)
    meta["pages"] = [page(2)]
    sign_in_with_facebook(client, second)
    assert client.get("/api/instagram/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "verify-me", "hub.challenge": "42"}).text == "42"
    assert deliver(client, dm("ig-1", "cust-a", "m1"), secret="wrong").status_code == 401
    assert deliver(client, dm("ig-1", "cust-a", "m1")).json()["received"] == 1
    assert deliver(client, dm("ig-unknown", "cust-x", "m2")).json()["received"] == 0
    lead = {"object": "page", "entry": [{"id": "page-2", "changes": [{"field": "leadgen", "value": {
        "leadgen_id": "L1", "field_data": [{"name": "full_name", "values": ["Aziz Karimov"]}, {"name": "phone_number", "values": ["+998901112233"]}]}}]}]}
    assert deliver(client, lead).json()["received"] == 1
    names = lambda h: {c["first_name"] for c in client.get("/api/contacts", headers=h).json()}  # noqa: E731
    assert "Dilshod" in names(first) and "Aziz" not in names(first)
    assert "Aziz" in names(second) and "Dilshod" not in names(second)


def test_one_account_one_company_and_disconnect(client: TestClient, register: Callable[[str], Headers], meta: dict[str, Any]) -> None:
    first, second = register("a@shop.uz"), register("b@shop.uz")
    assert sign_in_with_facebook(client, first) == "done"
    assert sign_in_with_facebook(client, second) == "instagram_in_use"
    after = client.delete("/api/instagram/connect", headers=first).json()
    assert after["page_id"] is None and not after["has_access_token"] and meta["unsubscribed"] == ["page-1"]
    assert sign_in_with_facebook(client, second) == "done"
