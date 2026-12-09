"""Thin client for the Meta Graph API (Instagram messaging through a Facebook Page token, and lead ads).

Kept separate so tests and the simulator never reach Meta: they patch these three functions.
"""

import logging
from typing import Any

import httpx

from app.core.errors import DomainError

GRAPH = "https://graph.facebook.com/v21.0"
log = logging.getLogger(__name__)


def _get(path: str, token: str, fields: str) -> dict[str, Any] | None:
    try:
        response = httpx.get(f"{GRAPH}/{path}", params={"fields": fields, "access_token": token}, timeout=10)
        response.raise_for_status()
        return response.json()  # type: ignore[no-any-return]
    except httpx.HTTPError as error:
        # Enrichment is best effort: the lead is still created from what the webhook carried.
        log.warning("Graph API read %s failed: %s", path, error)
        return None


def fetch_profile(token: str, user_id: str) -> dict[str, Any] | None:
    """Name and username of an Instagram user who messaged the account."""
    return _get(user_id, token, "name,username")


def fetch_lead(token: str, leadgen_id: str) -> dict[str, Any] | None:
    """Answers of a submitted lead form, with the ad and form it came from."""
    return _get(leadgen_id, token, "field_data,ad_id,form_id,created_time")


def send_message(token: str, recipient_id: str, text: str) -> str:
    """Sends a Direct reply; returns Meta's message id."""
    try:
        response = httpx.post(f"{GRAPH}/me/messages", params={"access_token": token},
                              json={"recipient": {"id": recipient_id}, "message": {"text": text}}, timeout=10)
        response.raise_for_status()
    except httpx.HTTPError as error:
        log.warning("Graph API send failed: %s", error)
        raise DomainError("Instagram did not accept the message", "instagram_send_failed") from error
    return str(response.json().get("message_id", ""))


# ── "Connect with Facebook" (the platform app) ──

def _call(method: str, path: str, params: dict[str, str]) -> dict[str, Any]:
    """A call the connection cannot go on without: a failure becomes a translated error for the admin."""
    try:
        response = httpx.request(method, f"{GRAPH}/{path}", params=params, timeout=15)
        response.raise_for_status()
        return response.json()  # type: ignore[no-any-return]
    except httpx.HTTPError as error:
        log.warning("Graph API %s %s failed: %s", method, path, error)
        raise DomainError("Facebook did not complete the connection", "meta_connect_failed") from error


def exchange_code(app_id: str, app_secret: str, redirect_uri: str, code: str) -> str:
    """OAuth code → short-lived user token."""
    data = _call("GET", "oauth/access_token", {"client_id": app_id, "client_secret": app_secret, "redirect_uri": redirect_uri, "code": code})
    return str(data["access_token"])


def long_lived_token(app_id: str, app_secret: str, token: str) -> str:
    """Short-lived (hours) → long-lived (60 days) user token; Page tokens derived from it do not expire."""
    data = _call("GET", "oauth/access_token", {"grant_type": "fb_exchange_token", "client_id": app_id, "client_secret": app_secret, "fb_exchange_token": token})
    return str(data["access_token"])


def list_pages(user_token: str) -> list[dict[str, Any]]:
    """The Pages the person manages, each with its token and linked Instagram professional account (if any)."""
    data = _call("GET", "me/accounts", {"access_token": user_token, "limit": "100",
                                         "fields": "id,name,access_token,instagram_business_account{id,username}"})
    return list(data.get("data", []))


def subscribe_page(page_id: str, page_token: str) -> None:
    """Makes Meta deliver this Page's events (Direct via its Instagram account, lead forms) to the app's webhook."""
    _call("POST", f"{page_id}/subscribed_apps", {"access_token": page_token, "subscribed_fields": "messages,leadgen"})


def unsubscribe_page(page_id: str, page_token: str) -> None:
    try:
        httpx.delete(f"{GRAPH}/{page_id}/subscribed_apps", params={"access_token": page_token}, timeout=10).raise_for_status()
    except httpx.HTTPError as error:  # disconnecting must work even if Meta already revoked the token
        log.warning("Graph API unsubscribe %s failed: %s", page_id, error)
