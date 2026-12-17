from datetime import datetime
from typing import Any, Literal

from app.schemas.base import Schema

# value: a list value / stage / reason; none: "not set"; total: the sum row; extra: a row under the table (no share).
RowKind = Literal["value", "none", "total", "extra"]


class Manager(Schema):
    id: str | None  # None = cards without an owner
    name: str


class ManagerRow(Schema):
    label: str
    # Translated on screen when set (good / bad / unset / none / total / overdue / today / warned).
    code: str | None = None
    kind: RowKind = "value"
    total: int
    by_owner: dict[str, int]  # owner id ("" = no owner) → count
    share: float | None = None
    warn: bool = False
    color: str | None = None  # stage colour for the funnel


class ManagerTable(Schema):
    key: str  # status | reasons | stages | custom:<key>
    title: str | None = None  # a custom field's label
    multi: bool = False  # a multi-list field: one lead may count in several rows
    rows: list[ManagerRow]


class ClientLead(Schema):
    id: str
    number: int
    name: str
    created_at: datetime
    stage_id: str | None
    contact_name: str | None
    phone: str | None
    custom: dict[str, Any]
    owner_id: str | None
    lead_status: str | None
    reject_reason: str | None
    note: str | None
    last_contact: datetime | None
    next_contact: datetime | None
    overdue: bool
    reason_missing: bool


class ClientKpis(Schema):
    total: int
    good: int
    bad: int
    overdue: int
    today: int


class ClientReport(Schema):
    kpis: ClientKpis
    managers: list[Manager]
    tables: list[ManagerTable]
    leads: list[ClientLead]
