"""The database side of the Telegram listener: where to resume, and storing one parsed lead."""

from collections.abc import Callable
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Activity
from app.schemas.instagram import BotLeadIn
from app.services import instagram, instagram_bot, telegram_rules
from app.services.telegram_leads.parser import Lead

# Convers stamps leads in Uzbekistan time; the server clock is UTC.
LOCAL = ZoneInfo("Asia/Tashkent")
Sessions = Callable[[], Session]


def external_id(chat_id: int, message_id: int) -> str:
    return f"{instagram_bot.PREFIX}{chat_id}:{message_id}"


def payload(lead: Lead, chat_id: int, message_id: int) -> BotLeadIn:
    when: datetime | None = lead.lead_time.replace(tzinfo=LOCAL) if lead.lead_time else None
    return BotLeadIn(external_id=external_id(chat_id, message_id), instagram_username=lead.username, name=lead.name, phone=lead.phone,
                     telegram_username=lead.telegram, comment=lead.comment, ad=(lead.ad or None) and lead.ad[:200],
                     tags=lead.tags[:20], time=when)


def _stored_leads_max(db: Session, workspace_id: str, chat_id: int) -> int:
    prefix = external_id(chat_id, 0)[:-1]
    ids = db.scalars(select(Activity.external_id).where(Activity.workspace_id == workspace_id, Activity.external_id.like(f"{prefix}%")))
    return max((int(i.removeprefix(prefix)) for i in ids if i and i.removeprefix(prefix).isdigit()), default=0)


def position(sessions: Sessions, token: str, chat_id: int) -> int | None:
    """Where to resume: the stored position, else (older workspaces) the newest lead already in the CRM; None = this
    workspace never followed the group — the listener then takes only the newest lead."""
    with sessions() as db:
        workspace_id = instagram.integration_by_token(db, token).workspace_id
        stored = telegram_rules.rules_for(db, workspace_id).last_message_id
        db.commit()
        return stored if stored is not None else (_stored_leads_max(db, workspace_id, chat_id) or None)


def mark(sessions: Sessions, token: str, message_id: int) -> None:
    """Moves the position forward (never back), so a restart continues after this message."""
    with sessions() as db:
        rules = telegram_rules.rules_for(db, instagram.integration_by_token(db, token).workspace_id)
        if rules.last_message_id is None or message_id > rules.last_message_id:
            rules.last_message_id = message_id
        db.commit()


def store(sessions: Sessions, token: str, lead: Lead, chat_id: int, message_id: int, live: bool = True) -> instagram_bot.Outcome:
    with sessions() as db:
        integration = instagram.integration_by_token(db, token)
        return instagram_bot.ingest(db, integration, payload(lead, chat_id, message_id), count_skip=live)


def beat(sessions: Sessions, token: str, error: str | None = None) -> bool:
    """Heartbeat (plus the last error) for the settings screen; returns whether the bot is switched on."""
    with sessions() as db:
        return telegram_rules.beat(db, instagram.integration_by_token(db, token).workspace_id, error)
