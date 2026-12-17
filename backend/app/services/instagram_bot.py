"""Leads from the Telegram bot (telegram-bot/): Convers reads the Instagram Direct, posts a summary to a Telegram group,
the bot forwards it here. It lands like a Direct conversation: contact, Instagram lead, open deal and a note."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.db import utcnow
from app.core.phones import normalize_phone
from app.models import Activity, Company, Contact, Deal, InboundLead, InstagramIntegration, Stage, TelegramLeadSettings
from app.schemas.crm import social_handle
from app.schemas.instagram import BotLeadIn
from app.services import history, stage_reminders, telegram_rules
from app.services.instagram_leads import lead_for, new_contact, open_lead
from app.services.phone_match import find_contact

PREFIX = "tg:"


def _delivered(db: Session, workspace_id: str, external_id: str) -> Activity | None:
    """Every delivery leaves one note carrying its id, so a resend (bot restart, retry) is recognised."""
    return db.scalar(select(Activity).where(Activity.workspace_id == workspace_id, Activity.external_id == external_id))


def _existing_contact(db: Session, workspace_id: str, lead: BotLeadIn, phone: str | None) -> Contact | None:
    """Same phone, else same Instagram username — a returning customer is not duplicated."""
    if phone and (found := find_contact(db, workspace_id, phone)):
        return found
    username = (lead.instagram_username or "").lstrip("@")
    if not username:
        return None
    query = select(Contact).where(Contact.workspace_id == workspace_id, func.lower(Contact.instagram_username) == username.lower())
    return db.scalars(query).first()


def _new_contact(db: Session, integration: InstagramIntegration, lead: BotLeadIn, phone: str | None, owner_id: str | None) -> Contact:
    username = (lead.instagram_username or "").lstrip("@") or None
    name = lead.name or (f"@{username}" if username else phone or "Instagram")
    first, _, last = name.partition(" ")
    return new_contact(db, integration, first, last, owner_id=owner_id, phone=phone, instagram_username=username)


def _enrich(contact: Contact, lead: BotLeadIn, phone: str | None) -> None:
    """Fills what the CRM did not know yet; a contact a phone call created is named after its number until now."""
    contact.phone = contact.phone or phone
    contact.instagram_username = contact.instagram_username or (lead.instagram_username or "").lstrip("@") or None
    if lead.name and normalize_phone(contact.first_name) and not contact.last_name:
        contact.first_name, _, last = lead.name.partition(" ")
        contact.first_name, contact.last_name = contact.first_name[:80], last[:80]


def _open_deal_lead(db: Session, workspace_id: str, contact: Contact) -> InboundLead | None:
    """The contact's latest lead while its deal is still in progress: a repeat enquiry belongs to that deal."""
    lead = lead_for(db, workspace_id, contact.id)
    deal = db.get(Deal, lead.deal_id) if lead and lead.deal_id else None
    stage = db.get(Stage, deal.stage_id) if deal else None
    return lead if stage and not (stage.is_won or stage.is_lost) else None


def _note_body(lead: BotLeadIn) -> str:
    lines = [lead.comment or ""]
    if lead.ad:
        lines.append(f"Reklama: {lead.ad}")
    if lead.tags:
        lines.append(" | ".join(lead.tags))
    if lead.telegram_username:
        lines.append(f"Telegram: @{lead.telegram_username.lstrip('@')}")
    return "\n".join(line for line in lines if line).strip()


def _handle(value: str | None) -> str | None:
    try:
        return social_handle(value)
    except ValueError:
        return None


def _onto_client_board(db: Session, integration: InstagramIntegration, rules: TelegramLeadSettings, lead: BotLeadIn, contact: Contact | None,
                       phone: str | None, target: Stage | None, external_id: str, at: datetime) -> Contact:
    """The Clients board holds companies: a new person gets a client card in the chosen stage (no deal yet) and is its
    contact. A known person keeps their card, stage and owner."""
    if contact is not None:
        return contact
    owner = telegram_rules.next_owner(db, rules, integration)
    contact = _new_contact(db, integration, lead, phone, owner)
    client = Company(workspace_id=integration.workspace_id, owner_id=contact.owner_id, stage_id=target.id if target else None,
                     name=f"{contact.first_name} {contact.last_name}".strip()[:200],
                     instagram=_handle(lead.instagram_username), telegram=_handle(lead.telegram_username))
    db.add(client)
    db.flush()
    history.created(db, client, None)
    contact.company_id = client.id
    stage_reminders.schedule(db, client, target)
    db.add(InboundLead(workspace_id=integration.workspace_id, kind="message", external_id=external_id, contact_id=contact.id,
                       platform="instagram", ad_name=lead.ad, created_at=at))
    return contact


@dataclass(frozen=True)
class Outcome:
    id: str | None  # the deal (or lead) the message landed on
    created: bool  # False: a repeated delivery, or skipped
    skipped: str | None = None  # telegram_rules.skip_reason


def ingest(db: Session, integration: InstagramIntegration, lead: BotLeadIn, count_skip: bool = True) -> Outcome:
    """Stores one Convers lead by the workspace's Telegram rules; a repeated delivery changes nothing. A catch-up re-reads
    messages already judged, so it passes `count_skip=False` to keep the skipped counter honest."""
    external_id = PREFIX + lead.external_id.removeprefix(PREFIX)
    if done := _delivered(db, integration.workspace_id, external_id):
        return Outcome(done.deal_id or done.contact_id, False)
    rules = telegram_rules.rules_for(db, integration.workspace_id)
    if reason := telegram_rules.skip_reason(rules, lead):
        rules.skipped += count_skip and reason != "disabled"
        db.commit()
        return Outcome(None, False, reason)
    phone, at = normalize_phone(lead.phone), lead.time or utcnow()
    contact = _existing_contact(db, integration.workspace_id, lead, phone)
    target = telegram_rules.stage(db, rules, integration)
    # A repeat enquiry while the deal is open is a note on that deal, not a second lead (reports count people, not pings).
    inbound = _open_deal_lead(db, integration.workspace_id, contact) if contact else None
    if telegram_rules.is_client_stage(db, target):
        contact, deal_id = _onto_client_board(db, integration, rules, lead, contact, phone, target, external_id, at), (inbound.deal_id if inbound else None)
    else:
        if inbound is None:
            owner = telegram_rules.next_owner(db, rules, integration)
            contact = contact or _new_contact(db, integration, lead, phone, owner)
            inbound = open_lead(db, integration, contact, "message", external_id, at=at, stage=target, owner_id=owner)
            inbound.platform, inbound.ad_name = "instagram", lead.ad
        deal_id = inbound.deal_id
    assert contact is not None
    _enrich(contact, lead, phone)
    db.add(Activity(workspace_id=contact.workspace_id, owner_id=contact.owner_id, type="note", subject="Instagram lid (Convers)",
                    body=_note_body(lead) or None, external_id=external_id, contact_id=contact.id, deal_id=deal_id,
                    auto_logged=True, channel="instagram", created_at=at))
    integration.last_event_at = rules.last_lead_at = utcnow()
    db.commit()
    return Outcome(deal_id or contact.id, True)
