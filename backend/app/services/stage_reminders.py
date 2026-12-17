"""Stage-entry follow-ups: a client entering a stage with a reminder (e.g. "Qayta aloqa": next day 10:00) gets a task."""

from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import utcnow
from app.models import Activity, Company, Contact, Stage
from app.models.base import new_id

# Stage times are what the team reads on the wall clock in Uzbekistan.
LOCAL = ZoneInfo("Asia/Tashkent")


def due_at(stage: Stage, now: datetime | None = None) -> datetime | None:
    """`remind_days` calendar days from today, at `remind_time` (09:00 when unset), Uzbekistan time."""
    if not stage.remind_days:
        return None
    hour, minute = (int(x) for x in (stage.remind_time or "09:00").split(":"))
    day = (now or utcnow()).astimezone(LOCAL).date() + timedelta(days=stage.remind_days)
    return datetime.combine(day, time(hour, minute), LOCAL)


def schedule(db: Session, company: Company, stage: Stage | None) -> Activity | None:
    """Adds the follow-up task for a client that just entered `stage` (nothing when the stage has no reminder)."""
    when = due_at(stage) if stage else None
    if stage is None or when is None:
        return None
    company.id = company.id or new_id()  # a new card gets its id before the insert
    db.flush()  # the app's sessions don't autoflush: a contact just linked to the card must be visible
    contact = db.scalar(select(Contact.id).where(Contact.company_id == company.id).order_by(Contact.created_at).limit(1))
    task = Activity(workspace_id=company.workspace_id, owner_id=company.owner_id, type="task", subject=f"{stage.name} — {company.name}"[:200],
                    due_at=when, remind_at=when, company_id=company.id, contact_id=contact, auto_logged=True)
    db.add(task)
    return task
