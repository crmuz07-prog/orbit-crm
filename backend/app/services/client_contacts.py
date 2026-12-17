"""Last and next contact of client cards: the latest done conversation and the earliest open task (card or its people)."""

from collections import defaultdict
from datetime import datetime

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import Activity, Contact

CONVERSATIONS = ("call", "message", "meeting", "email")


def people_of(db: Session, company_ids: list[str]) -> dict[str, list[Contact]]:
    found: dict[str, list[Contact]] = defaultdict(list)
    for contact in db.scalars(select(Contact).where(Contact.company_id.in_(company_ids)).order_by(Contact.created_at)):
        found[contact.company_id or ""].append(contact)
    return found


def contact_dates(db: Session, workspace_id: str, people: dict[str, list[Contact]], company_ids: list[str]) -> tuple[dict[str, datetime], dict[str, datetime]]:
    """(last, next) per company id."""
    card_of = {c.id: company_id for company_id, contacts in people.items() for c in contacts}
    query = select(Activity).where(Activity.workspace_id == workspace_id,
                                   or_(Activity.company_id.in_(company_ids), Activity.contact_id.in_(list(card_of))))
    last: dict[str, datetime] = {}
    upcoming: dict[str, datetime] = {}
    for a in db.scalars(query):
        card = a.company_id if a.company_id in company_ids else card_of.get(a.contact_id or "")
        if not card:
            continue
        if not a.done and a.due_at and (card not in upcoming or a.due_at < upcoming[card]):
            upcoming[card] = a.due_at
        when = a.due_at or a.created_at
        if a.done and a.type in CONVERSATIONS and when and (card not in last or when > last[card]):
            last[card] = when
    return last, upcoming
