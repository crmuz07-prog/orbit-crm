"""Business rules plugged into the generic CRUD as hooks."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.db import utcnow
from app.core.errors import BadRequest, Conflict
from app.models import Company, Deal, Pipeline, Stage
from app.services.crud import count_rows
from app.services import stage_reminders
from app.services.custom_fields import clean_custom


def apply_deal_stage_rules(db: Session, deal: Deal, changed: set[str]) -> None:
    """Keeps closed_at / lost_reason consistent with the kind of stage the deal is in, and times the stage."""
    if "stage_id" not in changed:
        return
    deal.stage_entered_at = utcnow()
    stage = db.get(Stage, deal.stage_id)
    if stage is None:
        return
    if not stage.is_closed:
        deal.closed_at = None
        deal.lost_reason = None
        return
    deal.closed_at = utcnow()
    if stage.is_won:
        deal.lost_reason = None


def ensure_stage_kind(db: Session, stage_id: str | None, kind: str) -> None:
    """Deals live on deal pipelines and client companies on client pipelines — a stage id from the other board is refused."""
    if stage_id is None:
        return
    actual = db.scalar(select(Pipeline.kind).join(Stage, Stage.pipeline_id == Pipeline.id).where(Stage.id == stage_id))
    if actual != kind:
        raise BadRequest("This stage belongs to another kind of pipeline", "stage_kind")


def before_company_save(db: Session, company: Company, changed: set[str]) -> None:
    if "stage_id" in changed:
        ensure_stage_kind(db, company.stage_id, "clients")
        stage = db.get(Stage, company.stage_id) if company.stage_id else None
        if not (stage and stage.is_lost):
            company.lost_reason = None
        stage_reminders.schedule(db, company, stage)
    if "custom" in changed:
        clean_custom(db, company)


def before_deal_save(db: Session, deal: Deal, changed: set[str]) -> None:
    if "stage_id" in changed:
        ensure_stage_kind(db, deal.stage_id, "deals")
    apply_deal_stage_rules(db, deal, changed)
    if "custom" in changed:
        clean_custom(db, deal)


def ensure_not_last_closed(db: Session, stage: Stage) -> None:
    """Won / lost drop zones, win rate and lost reasons need one won and one lost stage in every pipeline."""
    if not stage.is_closed or db.scalar(select(Pipeline.kind).where(Pipeline.id == stage.pipeline_id)) == "clients":
        return  # client pipelines have no won stage; their reason stages are optional
    kind = Stage.is_won if stage.is_won else Stage.is_lost
    others = db.scalar(select(func.count()).select_from(Stage).where(
        Stage.workspace_id == stage.workspace_id, Stage.pipeline_id == stage.pipeline_id, kind.is_(True), Stage.id != stage.id))
    if not others:
        raise Conflict("A pipeline keeps at least one won and one lost stage", "last_won_stage" if stage.is_won else "last_lost_stage")


def guard_stage_delete(db: Session, stage: Stage) -> None:
    ensure_not_last_closed(db, stage)
    if count_rows(db, Deal, stage_id=stage.id):
        raise Conflict("Move the deals out of this stage before deleting it", "stage_has_deals")
