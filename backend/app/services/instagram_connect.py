"""Connect with Facebook: one platform Meta app for every company (how amoCRM, Kommo and HubSpot connect Instagram).

The admin signs in to Facebook and picks the Page linked to their Instagram; the CRM keeps that Page's token, subscribes
the Page to the app's webhooks, and routes every delivery to the company by Instagram account id or Page id.
"""

import json
import logging
from datetime import timedelta
from typing import Any
from urllib.parse import urlencode

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import Conflict, DomainError, Forbidden
from app.core.security import create_purpose_token, decode_purpose_token
from app.models import InstagramIntegration, Workspace
from app.services import billing, instagram, instagram_graph as graph

log = logging.getLogger(__name__)
PURPOSE = "ig-connect"
STATE_TTL = timedelta(minutes=10)
DIALOG = "https://www.facebook.com/v21.0/dialog/oauth"
SCOPES = ",".join([
    "instagram_basic", "instagram_manage_messages", "pages_show_list", "pages_manage_metadata",
    "pages_read_engagement", "leads_retrieval", "business_management",
])


def available() -> bool:
    s = get_settings()
    return bool(s.meta_app_id and s.meta_app_secret)


def _require_app() -> tuple[str, str]:
    s = get_settings()
    if not (s.meta_app_id and s.meta_app_secret):
        raise Conflict("Connecting with Facebook is not set up on this server", "meta_not_configured")
    return s.meta_app_id, s.meta_app_secret


def redirect_uri() -> str:
    return f"{get_settings().api_url.rstrip('/')}/api/instagram/connect/callback"


def return_url(result: str) -> str:
    """Where the browser lands after Facebook: the Instagram settings, with the outcome for a toast."""
    return f"{get_settings().frontend_url.rstrip('/')}/settings?s=instagram&connect={result}"


def start_url(workspace_id: str, user_id: str) -> str:
    app_id, _ = _require_app()
    state = create_purpose_token({"wid": workspace_id, "uid": user_id}, PURPOSE, STATE_TTL)
    params = {"client_id": app_id, "redirect_uri": redirect_uri(), "state": state, "response_type": "code"}
    config_id = get_settings().meta_config_id
    params.update({"config_id": config_id} if config_id else {"scope": SCOPES})
    return f"{DIALOG}?{urlencode(params)}"


def _workspace_of(state: str) -> str:
    claims = decode_purpose_token(state, PURPOSE)
    if not claims:
        raise Forbidden("The connection link has expired; start again", "invalid_token")
    return str(claims["wid"])


def _option(page: dict[str, Any]) -> dict[str, str]:
    ig = page.get("instagram_business_account") or {}
    return {"id": str(page["id"]), "name": str(page.get("name") or ""), "token": str(page.get("access_token") or ""),
            "ig_id": str(ig.get("id") or ""), "ig_username": str(ig.get("username") or "")}


def finish(db: Session, code: str, state: str) -> str:
    """Meta's redirect after sign-in; returns the result code shown to the admin."""
    workspace_id = _workspace_of(state)
    app_id, app_secret = _require_app()
    user_token = graph.long_lived_token(app_id, app_secret, graph.exchange_code(app_id, app_secret, redirect_uri(), code))
    options = [_option(p) for p in graph.list_pages(user_token) if p.get("instagram_business_account")]
    integration = instagram.integration_for(db, workspace_id)
    if not options:
        return "no_pages"
    if len(options) == 1:
        connect(db, integration, options[0])
        return "done"
    integration.pending_pages = json.dumps(options)
    db.commit()
    return "pick"


def pending(integration: InstagramIntegration) -> list[dict[str, str]]:
    """The Pages to pick from, without their tokens (those never leave the server)."""
    options = json.loads(integration.pending_pages) if integration.pending_pages else []
    return [{k: o[k] for k in ("id", "name", "ig_username")} for o in options]


def choose(db: Session, integration: InstagramIntegration, page_id: str) -> None:
    options = json.loads(integration.pending_pages) if integration.pending_pages else []
    option = next((o for o in options if o["id"] == page_id), None)
    if option is None:
        raise Conflict("Sign in with Facebook again to pick a Page", "meta_pick_expired")
    connect(db, integration, option)


def connect(db: Session, integration: InstagramIntegration, option: dict[str, str]) -> None:
    taken = db.scalar(select(InstagramIntegration.id).where(
        InstagramIntegration.workspace_id != integration.workspace_id,
        or_(InstagramIntegration.ig_account_id == option["ig_id"], InstagramIntegration.page_id == option["id"])))
    if taken:
        raise Conflict("This Instagram account is already connected to another company", "instagram_in_use")
    graph.subscribe_page(option["id"], option["token"])
    integration.page_id, integration.page_name, integration.access_token = option["id"], option["name"], option["token"]
    integration.ig_account_id, integration.ig_username = option["ig_id"], option["ig_username"] or None
    integration.pending_pages = None
    db.commit()


def disconnect(db: Session, integration: InstagramIntegration) -> None:
    if integration.page_id and integration.access_token:
        graph.unsubscribe_page(integration.page_id, integration.access_token)
    for field in ("page_id", "page_name", "access_token", "ig_account_id", "ig_username", "pending_pages"):
        setattr(integration, field, None)
    db.commit()


def _owner(db: Session, obj: str, entry_id: str) -> InstagramIntegration | None:
    column = InstagramIntegration.ig_account_id if obj == "instagram" else InstagramIntegration.page_id
    integration = db.scalar(select(InstagramIntegration).where(column == entry_id, InstagramIntegration.page_id.is_not(None)))
    if integration is None:
        return None
    try:
        billing.ensure_open(db.get(Workspace, integration.workspace_id))  # type: ignore[arg-type]
    except DomainError:
        return None  # a closed company's leads are not taken in; Meta must still get a 200 for the rest
    return integration


def route(db: Session, payload: dict[str, Any]) -> int:
    """One delivery of the app's webhook can carry entries of several companies: each goes to its owner."""
    obj, created = str(payload.get("object") or ""), 0
    for entry in payload.get("entry", []):
        integration = _owner(db, obj, str(entry.get("id") or ""))
        if integration is None:
            log.info("Meta webhook entry for an unknown account %s/%s skipped", obj, entry.get("id"))
            continue
        created += instagram.ingest(db, integration, {"object": obj, "entry": [entry]})
    return created
