"""Leads from the Telegram bot (telegram-bot/): Convers reads the Instagram Direct, posts a summary to a Telegram group,
the bot forwards it here. It lands like a Direct conversation: contact, Instagram lead, open deal and a note."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.db import utcnow
from app.core.phones import normalize_phone
from app.models import Activity, Contact, Deal, InboundLead, InstagramIntegration, Stage
from app.schemas.instagram import BotLeadIn
from app.services.instagram_leads import lead_for, new_contact, open_lead
from app.services.phone_match import find_contact

PREFIX = "tg:"


def _delivered(db: Session, workspace_id: str, external_id: str) -> Activity | None:
    """Every delivery leaves one note carrying its id, so a resend (bot restart, retry) is recognised."""
    return db.scalar(select(Activity).where(Activity.workspace_id == workspace_id, Activity.external_id == external_id))


def _contact(db: Session, integration: InstagramIntegration, lead: BotLeadIn, phone: str | None) -> Contact:
    """Same phone, else same Instagram username, else a new person — a returning customer is not duplicated."""
    if phone and (found := find_contact(db, integration.workspace_id, phone)):
        return found
    username = (lead.instagram_username or "").lstrip("@") or None
    if username:
        query = select(Contact).where(Contact.workspace_id == integration.workspace_id, func.lower(Contact.instagram_username) == username.lower())
        if found := db.scalars(query).first():
            return found
    name = lead.name or (f"@{username}" if username else phone or "Instagram")
    first, _, last = name.partition(" ")
    return new_contact(db, integration, first, last, phone=phone, instagram_username=username)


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


def ingest(db: Session, integration: InstagramIntegration, lead: BotLeadIn) -> tuple[str, bool]:
    """Returns (deal or lead id, whether anything new was written); a repeated delivery changes nothing."""
    external_id = PREFIX + lead.external_id.removeprefix(PREFIX)
    if done := _delivered(db, integration.workspace_id, external_id):
        return done.deal_id or done.id, False
    phone = normalize_phone(lead.phone)
    contact = _contact(db, integration, lead, phone)
    _enrich(contact, lead, phone)
    at = lead.time or utcnow()
    # A repeat enquiry while the deal is open is a note on that deal, not a second lead (reports count people, not pings).
    inbound = _open_deal_lead(db, integration.workspace_id, contact)
    if inbound is None:
        inbound = open_lead(db, integration, contact, "message", external_id, at=at)
        inbound.platform, inbound.ad_name = "instagram", lead.ad
    db.add(Activity(workspace_id=contact.workspace_id, owner_id=contact.owner_id, type="note", subject="Instagram lid (Convers)",
                    body=_note_body(lead) or None, external_id=external_id, contact_id=contact.id, deal_id=inbound.deal_id,
                    auto_logged=True, channel="instagram", created_at=at))
    integration.last_event_at = utcnow()
    db.commit()
    return inbound.deal_id or inbound.id, True
