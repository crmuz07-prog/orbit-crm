"""Client lead reports (Paket Makon's Google Sheets reports): lead status, rejection reasons, stages and list fields,
each by manager, plus the lead list. A lead is a client card created in the period on the chosen client pipeline."""

from collections.abc import Callable, Iterable
from datetime import date, datetime, time, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.db import utcnow
from app.models import Company, CustomField, LostReason, Pipeline, Stage
from app.schemas.client_reports import ClientKpis, ClientLead, ClientReport, Manager, ManagerRow, ManagerTable
from app.services.client_contacts import contact_dates, people_of
from app.services.custom_fields import fields_for
from app.services.importer.values import local_zone
from app.services.reports import local_day_range
from app.services.team import members
from app.services.visibility import Visibility

Labels = Callable[[Company], Iterable[str | None]]


class Grid:
    """Counts per row label and owner; share is of `base` (the leads the table is about)."""

    def __init__(self, leads: list[Company], base: int) -> None:
        self.leads, self.base = leads, base

    def row(self, label: str, match: Callable[[Company], bool], **extra: object) -> ManagerRow:
        hits = [c for c in self.leads if match(c)]
        by_owner: dict[str, int] = {}
        for c in hits:
            by_owner[c.owner_id or ""] = by_owner.get(c.owner_id or "", 0) + 1
        share = None if extra.get("kind") == "extra" else (len(hits) / self.base * 100 if self.base else 0)
        return ManagerRow(label=label, total=len(hits), by_owner=by_owner, share=share, **extra)  # type: ignore[arg-type]

    def table(self, key: str, values: list[str], labels: Labels, *, title: str | None = None, multi: bool = False,
              warn: frozenset[str] = frozenset()) -> ManagerTable:
        """One row per value (in the given order), then "not set" and the total."""
        rows = [self.row(v, lambda c, v=v: v in labels(c), warn=v in warn) for v in values]
        rows.append(self.row("", lambda c: not any(labels(c)), code="none", kind="none"))
        rows.append(self.row("", lambda c: True, code="total", kind="total"))
        return ManagerTable(key=key, rows=rows, title=title, multi=multi)


def _leads(db: Session, workspace_id: str, pipeline: Pipeline, start: date, end: date, visible: Visibility) -> list[Company]:
    stage_ids = select(Stage.id).where(Stage.pipeline_id == pipeline.id)
    on_board = or_(Company.stage_id.in_(stage_ids), Company.stage_id.is_(None)) if pipeline.is_default else Company.stage_id.in_(stage_ids)
    since, until = local_day_range(start, end)
    query = select(Company).where(Company.workspace_id == workspace_id, on_board, Company.created_at >= since, Company.created_at < until)
    return [c for c in db.scalars(query.order_by(Company.created_at)) if visible.allows(c)]


def _values(company: Company, field: CustomField) -> list[str | None]:
    value = (company.custom or {}).get(field.key)
    return [str(v) for v in value] if isinstance(value, list) else [str(value)] if value not in (None, "") else []


def _field_table(leads: list[Company], field: CustomField) -> ManagerTable:
    grid = Grid(leads, len(leads))
    table = grid.table(f"custom:{field.key}", list(field.options), lambda c: _values(c, field),
                       title=field.label, multi=field.type == "multiselect", warn=frozenset(field.warn_options))
    if field.warn_options:
        table.rows.append(grid.row("", lambda c: any(v in field.warn_options for v in _values(c, field)), code="warned", kind="value", warn=True))
    return table


def client_report(db: Session, workspace_id: str, pipeline: Pipeline, start: date, end: date, visible: Visibility, now: datetime | None = None) -> ClientReport:
    leads = _leads(db, workspace_id, pipeline, start, end, visible)
    ids = [c.id for c in leads]
    people = people_of(db, ids)
    last, upcoming = contact_dates(db, workspace_id, people, ids)
    zone = local_zone()
    today = datetime.combine((now or utcnow()).astimezone(zone).date(), time(), zone)
    tomorrow = today + timedelta(days=1)
    overdue = {c.id for c in leads if c.id in upcoming and upcoming[c.id] < today}
    due_today = {c.id for c in leads if c.id in upcoming and today <= upcoming[c.id] < tomorrow}

    stages = list(db.scalars(select(Stage).where(Stage.pipeline_id == pipeline.id).order_by(Stage.position)))
    default_stage = stages[0].id if pipeline.is_default and stages else None
    stage_of = {c.id: c.stage_id or default_stage for c in leads}
    bad = [c for c in leads if c.lead_status == "bad"]
    reasons = [r.name for r in db.scalars(select(LostReason).where(LostReason.workspace_id == workspace_id, LostReason.kind == "clients").order_by(LostReason.position))]
    extra_reasons = sorted({c.reject_reason for c in bad if c.reject_reason and c.reject_reason not in reasons})

    all_grid = Grid(leads, len(leads))
    status = ManagerTable(key="status", rows=[all_grid.row("", lambda c, s=s: c.lead_status == s, code=s) for s in ("good", "bad")]
                          + [all_grid.row("", lambda c: c.lead_status is None, code="unset", kind="none"), all_grid.row("", lambda c: True, code="total", kind="total")])
    reason_table = Grid(bad, len(bad)).table("reasons", reasons + extra_reasons, lambda c: [c.reject_reason])
    stage_grid = Grid(leads, len(leads))
    stage_rows = [stage_grid.row(s.name, lambda c, s=s: stage_of[c.id] == s.id, color=s.color) for s in stages]
    stage_rows += [stage_grid.row("", lambda c: stage_of[c.id] is None, code="none", kind="none"), stage_grid.row("", lambda c: True, code="total", kind="total"),
                   stage_grid.row("", lambda c: c.id in overdue, code="overdue", kind="extra"), stage_grid.row("", lambda c: c.id in due_today, code="today", kind="extra")]
    tables = [status, reason_table, ManagerTable(key="stages", rows=stage_rows)]
    tables += [_field_table(leads, f) for f in fields_for(db, workspace_id, "company") if f.type in ("select", "multiselect")]

    names = {m.user_id: u.full_name for m, u in members(db, workspace_id)}
    owners = list(dict.fromkeys(c.owner_id for c in leads))
    managers = [Manager(id=o, name=names.get(o, "—")) for o in owners if o] + ([Manager(id=None, name="")] if None in owners else [])
    rows = [ClientLead(id=c.id, number=i, name=c.name, created_at=c.created_at, stage_id=stage_of[c.id],
                       contact_name=(people.get(c.id) or [None])[0] and f"{people[c.id][0].first_name} {people[c.id][0].last_name}".strip(),
                       phone=next((p.phone for p in people.get(c.id, []) if p.phone), None), custom=c.custom or {}, owner_id=c.owner_id,
                       lead_status=c.lead_status, reject_reason=c.reject_reason, note=c.lost_reason, last_contact=last.get(c.id),
                       next_contact=upcoming.get(c.id), overdue=c.id in overdue, reason_missing=c.lead_status == "bad" and not c.reject_reason)
            for i, c in enumerate(leads, start=1)]
    kpis = ClientKpis(total=len(leads), good=sum(c.lead_status == "good" for c in leads), bad=len(bad), overdue=len(overdue), today=len(due_today))
    return ClientReport(kpis=kpis, managers=managers, tables=tables, leads=rows)
