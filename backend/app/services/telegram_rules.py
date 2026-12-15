"""The workspace's rules for Convers Telegram leads: which ones to take, where they land, who owns them."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import utcnow
from app.models import InstagramIntegration, Pipeline, Stage, TelegramLeadSettings
from app.schemas.instagram import BotLeadIn
from app.services.instagram_leads import target_stage
from app.services.visibility import workspace_user_ids


def rules_for(db: Session, workspace_id: str) -> TelegramLeadSettings:
    rules = db.scalar(select(TelegramLeadSettings).where(TelegramLeadSettings.workspace_id == workspace_id))
    if rules is None:
        rules = TelegramLeadSettings(workspace_id=workspace_id, rotation_user_ids=[], filter_tags=[])
        db.add(rules)
        db.flush()
    return rules


def skip_reason(rules: TelegramLeadSettings, lead: BotLeadIn) -> str | None:
    """Why this lead is not taken (None = take it). Tags match any-of, case-insensitively; the ad by substring."""
    if not rules.enabled:
        return "disabled"
    wanted = {str(t).casefold() for t in rules.filter_tags or []}
    if wanted and not wanted & {t.casefold() for t in lead.tags}:
        return "tags"
    if rules.filter_ad and rules.filter_ad.casefold() not in (lead.ad or "").casefold():
        return "ad"
    if rules.require_phone and not lead.phone:
        return "phone"
    if rules.since and (lead.time or utcnow()) < rules.since:
        return "since"
    return None


def default_client_stage(db: Session, workspace_id: str) -> Stage | None:
    """First stage of the default client pipeline: where a new Telegram lead waits on the Clients board."""
    query = (select(Stage).join(Pipeline, Pipeline.id == Stage.pipeline_id)
             .where(Pipeline.workspace_id == workspace_id, Pipeline.kind == "clients")
             .order_by(Pipeline.is_default.desc(), Pipeline.position, Stage.position))
    return db.scalars(query).first()


def stage(db: Session, rules: TelegramLeadSettings, integration: InstagramIntegration) -> Stage | None:
    """The chosen stage (a client or a deal stage); unset: the Clients board, else the old deal fallback."""
    own = db.get(Stage, rules.stage_id) if rules.stage_id else None
    if own and own.workspace_id == rules.workspace_id:
        return own
    return default_client_stage(db, rules.workspace_id) or target_stage(db, integration)


def is_client_stage(db: Session, stage: Stage | None) -> bool:
    pipeline = db.get(Pipeline, stage.pipeline_id) if stage else None
    return bool(pipeline and pipeline.kind == "clients")


def next_owner(db: Session, rules: TelegramLeadSettings, integration: InstagramIntegration) -> str | None:
    """Round robin over the chosen members still in the workspace; else the Telegram owner; else the Instagram one."""
    members = workspace_user_ids(db, rules.workspace_id)
    rotation = [u for u in rules.rotation_user_ids or [] if u in members]
    if rotation:
        owner = rotation[rules.rotation_cursor % len(rotation)]
        rules.rotation_cursor = (rules.rotation_cursor + 1) % len(rotation)
        return owner
    return next((u for u in (rules.owner_id, integration.owner_id) if u and u in members), None)


def beat(db: Session, workspace_id: str, error: str | None = None, at: datetime | None = None) -> bool:
    """The listener's heartbeat (and last error); returns whether the bot is switched on."""
    rules = rules_for(db, workspace_id)
    rules.heartbeat_at = at or utcnow()
    if error:
        rules.last_error, rules.last_error_at = error[:500], rules.heartbeat_at
    db.commit()
    return rules.enabled
