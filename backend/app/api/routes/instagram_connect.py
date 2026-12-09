"""Connect with Facebook (the platform Meta app): OAuth start / callback / page pick / disconnect, and the app's webhook."""

import json
import logging
from typing import Any

from fastapi import APIRouter, Header, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import PlainTextResponse, RedirectResponse

from app.api.deps import DB, AdminCtx
from app.api.routes.instagram import settings_out
from app.core.config import get_settings
from app.core.errors import DomainError, Forbidden
from app.schemas.instagram import ChoosePageIn, InstagramSettingsOut
from app.services import instagram, instagram_connect

router = APIRouter(prefix="/instagram", tags=["instagram"])
log = logging.getLogger(__name__)


@router.get("/connect/start")
def start(ctx: AdminCtx) -> dict[str, str]:
    return {"url": instagram_connect.start_url(ctx.workspace_id, ctx.user.id)}


@router.get("/connect/callback")
def callback(db: DB, code: str | None = None, state: str | None = None, error: str | None = None) -> RedirectResponse:
    """Meta sends the browser here after sign-in; it always goes back to the settings with the outcome."""
    if error or not code or not state:
        return RedirectResponse(instagram_connect.return_url("cancelled"))
    try:
        result = instagram_connect.finish(db, code, state)
    except DomainError as failure:
        log.warning("Instagram connect failed: %s", failure.code)
        result = failure.code if failure.code in ("instagram_in_use", "invalid_token") else "failed"
    return RedirectResponse(instagram_connect.return_url(result))


@router.post("/connect/choose", response_model=InstagramSettingsOut)
def choose(payload: ChoosePageIn, ctx: AdminCtx) -> InstagramSettingsOut:
    integration = instagram.integration_for(ctx.db, ctx.workspace_id)
    instagram_connect.choose(ctx.db, integration, payload.page_id)
    return settings_out(integration)


@router.delete("/connect", response_model=InstagramSettingsOut)
def disconnect(ctx: AdminCtx) -> InstagramSettingsOut:
    integration = instagram.integration_for(ctx.db, ctx.workspace_id)
    instagram_connect.disconnect(ctx.db, integration)
    return settings_out(integration)


@router.get("/webhook", response_class=PlainTextResponse)
def verify_app_webhook(mode: str = Query(alias="hub.mode"), verify_token: str = Query(alias="hub.verify_token"),
                       challenge: str = Query(alias="hub.challenge")) -> str:
    """The app's subscription handshake (set once in the Meta app's Webhooks settings)."""
    expected = get_settings().meta_verify_token
    if mode != "subscribe" or not expected or verify_token != expected:
        raise Forbidden("Verify token does not match", "invalid_verify_token")
    return challenge


@router.post("/webhook")
async def app_webhook(request: Request, db: DB, x_hub_signature_256: str | None = Header(default=None)) -> dict[str, Any]:
    body = await request.body()
    instagram.check_signature(get_settings().meta_app_secret, body, x_hub_signature_256)
    try:
        payload = json.loads(body)
    except ValueError as error:
        raise DomainError("Body is not JSON", "invalid_payload") from error
    return {"received": await run_in_threadpool(instagram_connect.route, db, payload)}
