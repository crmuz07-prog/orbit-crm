"""Clearing one company's CRM records (superadmin): the records go, everything the platform owner manages stays."""

import logging

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.errors import BadRequest, NotFound
from app.models import Activity, Company, Contact, Deal, InboundLead, RecordEvent, Workspace
from app.schemas.admin import RecordCounts

log = logging.getLogger(__name__)

# Children before parents, so no foreign key ever points at a deleted row mid-way.
_ORDER = (("events", RecordEvent), ("leads", InboundLead), ("activities", Activity), ("deals", Deal), ("contacts", Contact), ("companies", Company))


def _workspace(db: Session, workspace_id: str) -> Workspace:
    workspace = db.get(Workspace, workspace_id)
    if workspace is None:
        raise NotFound("Company not found", "not_found")
    return workspace


def record_counts(db: Session, workspace_id: str) -> RecordCounts:
    _workspace(db, workspace_id)
    counts = {key: db.scalar(select(func.count()).select_from(model).where(model.workspace_id == workspace_id)) or 0 for key, model in _ORDER}
    return RecordCounts(**counts)


def clear_records(db: Session, workspace_id: str, confirm_name: str) -> RecordCounts:
    """Deletes contacts, client companies, deals, activities, inbound leads and history; users, memberships, payments,
    pipelines, fields, roles and integrations are kept. The exact company name guards against clearing the wrong one."""
    workspace = _workspace(db, workspace_id)
    if confirm_name.strip() != workspace.name.strip():
        raise BadRequest("The company name does not match", "confirm_mismatch")
    counts = record_counts(db, workspace_id)
    for _, model in _ORDER:
        db.execute(delete(model).where(model.workspace_id == workspace_id))
    db.commit()
    log.warning("[Orbit] cleared records of workspace %s: %s", workspace_id, counts.model_dump())
    return counts
