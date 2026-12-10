"""Superadmin clean-up of one company: clear its CRM records (the company stays) or delete the company completely."""

import logging

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.errors import BadRequest, NotFound
from app.models import Activity, Company, Contact, Deal, InboundLead, Membership, RecordEvent, User, Workspace
from app.schemas.admin import DeletedCompany, RecordCounts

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


def _confirmed(db: Session, workspace_id: str, confirm_name: str) -> Workspace:
    """The exact company name guards against wiping the wrong company."""
    workspace = _workspace(db, workspace_id)
    if confirm_name.strip() != workspace.name.strip():
        raise BadRequest("The company name does not match", "confirm_mismatch")
    return workspace


def _delete_records(db: Session, workspace_id: str) -> RecordCounts:
    counts = record_counts(db, workspace_id)
    for _, model in _ORDER:
        db.execute(delete(model).where(model.workspace_id == workspace_id))
    return counts


def clear_records(db: Session, workspace_id: str, confirm_name: str) -> RecordCounts:
    """Deletes contacts, client companies, deals, activities, inbound leads and history; users, memberships, payments,
    pipelines, fields, roles and integrations are kept."""
    _confirmed(db, workspace_id, confirm_name)
    counts = _delete_records(db, workspace_id)
    db.commit()
    log.warning("[Orbit] cleared records of workspace %s: %s", workspace_id, counts.model_dump())
    return counts


def _only_here(db: Session, workspace_id: str) -> list[str]:
    """Logins that belong to this company alone (superadmins and members of other companies are kept)."""
    members = set(db.scalars(select(Membership.user_id).where(Membership.workspace_id == workspace_id)))
    elsewhere = set(db.scalars(select(Membership.user_id).where(Membership.workspace_id != workspace_id, Membership.user_id.in_(members))))
    supers = set(db.scalars(select(User.id).where(User.id.in_(members), User.is_superadmin.is_(True))))
    return sorted(members - elsewhere - supers)


def delete_company(db: Session, workspace_id: str, confirm_name: str) -> DeletedCompany:
    """Removes the company completely. Records go first so `deals.stage_id` (RESTRICT) never blocks the cascade that then
    takes memberships, pipelines, fields, roles, teams, integrations and payments; logins only this company had go last."""
    _confirmed(db, workspace_id, confirm_name)
    counts = _delete_records(db, workspace_id)
    users = _only_here(db, workspace_id)
    db.execute(delete(Workspace).where(Workspace.id == workspace_id))
    if users:
        db.execute(delete(User).where(User.id.in_(users)))
    db.commit()
    log.warning("[Orbit] deleted workspace %s with %d users: %s", workspace_id, len(users), counts.model_dump())
    return DeletedCompany(records=counts, users_deleted=len(users))
