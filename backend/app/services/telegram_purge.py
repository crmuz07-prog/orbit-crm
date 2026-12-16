"""Clearing out what the Telegram bot imported: client cards it made that nobody has worked on yet."""

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.models import Activity, Company, Contact, Deal, InboundLead
from app.services.instagram_bot import PREFIX


def _untouched(db: Session, company: Company, bot_contacts: set[str]) -> bool:
    """Only the bot's own contacts, no deals, and nothing but automatic entries (bot notes) in its feed."""
    contacts = set(db.scalars(select(Contact.id).where(Contact.company_id == company.id)))
    if not contacts or not contacts <= bot_contacts:
        return False
    deal = db.scalar(select(Deal.id).where(or_(Deal.company_id == company.id, Deal.contact_id.in_(contacts))).limit(1))
    manual = db.scalar(select(Activity.id).where(or_(Activity.company_id == company.id, Activity.contact_id.in_(contacts)),
                                                 Activity.auto_logged.is_(False)).limit(1))
    return deal is None and manual is None


def candidates(db: Session, workspace_id: str, stage_id: str) -> list[Company]:
    """Client cards in this stage that the bot created and nobody has touched."""
    bot_contacts = set(db.scalars(select(InboundLead.contact_id).where(
        InboundLead.workspace_id == workspace_id, InboundLead.external_id.like(f"{PREFIX}%"), InboundLead.contact_id.is_not(None))))
    if not bot_contacts:
        return []
    query = select(Company).where(Company.workspace_id == workspace_id, Company.stage_id == stage_id,
                                  Company.id.in_(select(Contact.company_id).where(Contact.id.in_(bot_contacts))))
    return [c for c in db.scalars(query) if _untouched(db, c, bot_contacts)]  # type: ignore[arg-type]


def purge(db: Session, workspace_id: str, stage_id: str) -> int:
    """Deletes those cards with their contacts, notes and lead entries; returns how many cards went."""
    companies = candidates(db, workspace_id, stage_id)
    company_ids = [c.id for c in companies]
    contact_ids = list(db.scalars(select(Contact.id).where(Contact.company_id.in_(company_ids))))
    db.execute(delete(Activity).where(Activity.workspace_id == workspace_id,
                                      or_(Activity.contact_id.in_(contact_ids), Activity.company_id.in_(company_ids))))
    db.execute(delete(InboundLead).where(InboundLead.workspace_id == workspace_id, InboundLead.contact_id.in_(contact_ids)))
    db.execute(delete(Contact).where(Contact.workspace_id == workspace_id, Contact.id.in_(contact_ids)))
    db.execute(delete(Company).where(Company.workspace_id == workspace_id, Company.id.in_(company_ids)))
    db.commit()
    return len(company_ids)
