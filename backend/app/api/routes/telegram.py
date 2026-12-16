"""Settings → Integrations → Telegram bot: the Convers listener's rules and live status (owners and admins)."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.api.deps import AdminCtx
from app.core.config import get_settings
from app.core.db import utcnow
from app.core.errors import Forbidden
from app.models import Activity, Stage, TelegramLeadSettings
from app.schemas.telegram import PurgeIn, PurgeOut, TelegramSettingsOut, TelegramSettingsPatch
from app.services import crud, instagram, telegram_purge, telegram_rules
from app.services.instagram_bot import PREFIX
from app.services.visibility import workspace_user_ids

router = APIRouter(prefix="/telegram", tags=["telegram"])
LOCAL = ZoneInfo("Asia/Tashkent")
ALIVE = timedelta(seconds=90)  # three heartbeats


def _today_start() -> datetime:
    return datetime.now(LOCAL).replace(hour=0, minute=0, second=0, microsecond=0)


def _out(ctx: AdminCtx, rules: TelegramLeadSettings) -> TelegramSettingsOut:
    token = instagram.integration_for(ctx.db, ctx.workspace_id).webhook_token
    settings = get_settings()
    today = ctx.db.scalar(select(func.count()).select_from(Activity).where(
        Activity.workspace_id == ctx.workspace_id, Activity.external_id.like(f"{PREFIX}%"), Activity.created_at >= _today_start()))
    return TelegramSettingsOut(
        enabled=rules.enabled, stage_id=rules.stage_id, owner_id=rules.owner_id, rotation_user_ids=list(rules.rotation_user_ids or []),
        filter_tags=list(rules.filter_tags or []), filter_ad=rules.filter_ad, require_phone=rules.require_phone, since=rules.since,
        server_ready=settings.telegram_enabled and settings.tg_leads_token == token,
        connected=bool(rules.enabled and rules.heartbeat_at and utcnow() - rules.heartbeat_at < ALIVE),
        heartbeat_at=rules.heartbeat_at, last_lead_at=rules.last_lead_at, last_error=rules.last_error, last_error_at=rules.last_error_at,
        skipped=rules.skipped, leads_today=today or 0, bot_path="/api/instagram/bot-leads", bot_token=token,
    )


@router.get("/settings", response_model=TelegramSettingsOut)
def get_rules(ctx: AdminCtx) -> TelegramSettingsOut:
    rules = telegram_rules.rules_for(ctx.db, ctx.workspace_id)
    ctx.db.commit()
    return _out(ctx, rules)


@router.patch("/settings", response_model=TelegramSettingsOut)
def update_rules(payload: TelegramSettingsPatch, ctx: AdminCtx) -> TelegramSettingsOut:
    rules = telegram_rules.rules_for(ctx.db, ctx.workspace_id)
    changes = payload.model_dump(exclude_unset=True)
    if changes.get("stage_id"):
        crud.get_row(ctx.db, Stage, ctx.workspace_id, changes["stage_id"])
    members = workspace_user_ids(ctx.db, ctx.workspace_id)
    people = [changes.get("owner_id")] + (changes.get("rotation_user_ids") or [])
    if any(p and p not in members for p in people):
        raise Forbidden("Owners must be members of this workspace", "owner_out_of_scope")
    if "filter_tags" in changes:
        changes["filter_tags"] = list(dict.fromkeys(t.strip()[:60] for t in changes["filter_tags"] or [] if t.strip()))
    if "rotation_user_ids" in changes:
        changes["rotation_user_ids"], rules.rotation_cursor = list(dict.fromkeys(changes["rotation_user_ids"] or [])), 0
    if "filter_ad" in changes:
        changes["filter_ad"] = (changes["filter_ad"] or "").strip() or None
    if changes.get("since") and changes["since"].tzinfo is None:
        changes["since"] = changes["since"].replace(tzinfo=LOCAL)  # a bare date-time is Uzbekistan time, like Convers
    if changes.get("enabled") is False:
        rules.heartbeat_at = None
    for field, value in changes.items():
        setattr(rules, field, value)
    ctx.db.commit()
    return _out(ctx, rules)


@router.get("/purge", response_model=PurgeOut)
def purge_preview(ctx: AdminCtx, stage_id: str = Query()) -> PurgeOut:
    crud.get_row(ctx.db, Stage, ctx.workspace_id, stage_id)
    return PurgeOut(count=len(telegram_purge.candidates(ctx.db, ctx.workspace_id, stage_id)))


@router.post("/purge", response_model=PurgeOut)
def purge(payload: PurgeIn, ctx: AdminCtx) -> PurgeOut:
    """Deletes the bot's untouched client cards in one stage (the screen shows the count and asks first)."""
    crud.get_row(ctx.db, Stage, ctx.workspace_id, payload.stage_id)
    return PurgeOut(count=telegram_purge.purge(ctx.db, ctx.workspace_id, payload.stage_id))
