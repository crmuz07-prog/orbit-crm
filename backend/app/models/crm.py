from datetime import date, datetime
from typing import Any

from sqlalchemy import JSON, Date, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, UTCDateTime
from app.models.base import OwnedMixin, TenantMixin


def optional_fk(table: str) -> Mapped[str | None]:
    return mapped_column(ForeignKey(f"{table}.id", ondelete="SET NULL"), index=True, nullable=True)


class Pipeline(TenantMixin, Base):
    """A sales process with its own stages (amoCRM "voronka", Pipedrive pipeline)."""

    __tablename__ = "pipelines"

    name: Mapped[str] = mapped_column(String(80))
    position: Mapped[int] = mapped_column(default=0)
    is_default: Mapped[bool] = mapped_column(default=False)
    # deals | clients — client pipelines (the Clients board) reuse the same stages and editor; deal code sees deals only.
    kind: Mapped[str] = mapped_column(String(20), default="deals", server_default="deals", index=True)


class Stage(TenantMixin, Base):
    __tablename__ = "pipeline_stages"

    pipeline_id: Mapped[str] = mapped_column(ForeignKey("pipelines.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    position: Mapped[int] = mapped_column(default=0)
    probability: Mapped[int] = mapped_column(default=0)
    is_won: Mapped[bool] = mapped_column(default=False)
    is_lost: Mapped[bool] = mapped_column(default=False)
    color: Mapped[str] = mapped_column(String(20), default="slate")
    # The rule shown under the board column, e.g. "a lead may not stay here longer than 24 hours".
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Past this many days in the stage a deal is flagged as overdue (Pipedrive "rotting").
    max_days: Mapped[int | None] = mapped_column(nullable=True)
    # Client stages: a follow-up task this many days after a client enters, at this time ("HH:MM", Uzbekistan).
    remind_days: Mapped[int | None] = mapped_column(nullable=True)
    remind_time: Mapped[str | None] = mapped_column(String(5), nullable=True)
    # Deal stages: moving a deal here asks for the final weight and amount (an order never weighs exactly as ordered).
    asks_result: Mapped[bool] = mapped_column(default=False)

    @property
    def is_closed(self) -> bool:
        return self.is_won or self.is_lost


class Company(OwnedMixin, Base):
    __tablename__ = "companies"

    name: Mapped[str] = mapped_column(String(200))
    domain: Mapped[str | None] = mapped_column(String(200))
    industry: Mapped[str | None] = mapped_column(String(80))
    employees: Mapped[str | None] = mapped_column(String(40))
    country: Mapped[str | None] = mapped_column(String(80))
    city: Mapped[str | None] = mapped_column(String(80))
    annual_revenue: Mapped[float | None]
    lifecycle: Mapped[str] = mapped_column(String(20), default="lead")
    # Stage on the Clients board (a stage of a `clients` pipeline); empty = first stage of the default client pipeline.
    stage_id: Mapped[str | None] = mapped_column(ForeignKey("pipeline_stages.id", ondelete="SET NULL"), index=True, nullable=True)
    description: Mapped[str | None] = mapped_column(Text)
    # Handles without "@" (the card links them to t.me / instagram.com).
    telegram: Mapped[str | None] = mapped_column(String(100), nullable=True)
    instagram: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # Why the client is in a reason stage ("Mos emas", churned); cleared when it moves back to a normal stage.
    lost_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    # A client card is a lead: good (Sifatli) | bad (Sifatsiz); a bad one names a reason from the client list.
    lead_status: Mapped[str | None] = mapped_column(String(10), nullable=True)
    reject_reason: Mapped[str | None] = mapped_column(String(120), nullable=True)
    # Values of the workspace's client fields (custom_fields.entity = company), by field key.
    custom: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, server_default="{}")


class Contact(OwnedMixin, Base):
    __tablename__ = "contacts"

    company_id: Mapped[str | None] = optional_fk("companies")
    first_name: Mapped[str] = mapped_column(String(80))
    last_name: Mapped[str] = mapped_column(String(80), default="")
    email: Mapped[str | None] = mapped_column(String(255))
    phone: Mapped[str | None] = mapped_column(String(60))
    title: Mapped[str | None] = mapped_column(String(120))
    linkedin_url: Mapped[str | None] = mapped_column(String(300))
    # Instagram-scoped user id of a person who wrote to the company's account (Meta IGSID), and their handle.
    instagram_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    instagram_username: Mapped[str | None] = mapped_column(String(100), nullable=True)


class Deal(OwnedMixin, Base):
    __tablename__ = "deals"

    title: Mapped[str] = mapped_column(String(200))
    company_id: Mapped[str | None] = optional_fk("companies")
    contact_id: Mapped[str | None] = optional_fk("contacts")
    stage_id: Mapped[str] = mapped_column(ForeignKey("pipeline_stages.id", ondelete="RESTRICT"), index=True)
    amount: Mapped[float] = mapped_column(default=0)
    currency: Mapped[str] = mapped_column(String(3), default="UZS")
    # Goods sold by weight: amount = volume × price per kg (filled in by the UI, still editable).
    volume_kg: Mapped[float | None] = mapped_column(nullable=True)
    price_per_kg: Mapped[float | None] = mapped_column(nullable=True)
    # Goods specs (Paket Makon): "40x50", "ikki qavatli 12 mikron".
    size: Mapped[str | None] = mapped_column(String(60), nullable=True)
    thickness: Mapped[str | None] = mapped_column(String(120), nullable=True)
    expected_close_date: Mapped[date | None] = mapped_column(Date)
    priority: Mapped[str] = mapped_column(String(10), default="medium")
    source: Mapped[str | None] = mapped_column(String(40))
    lost_reason: Mapped[str | None] = mapped_column(Text)
    # A small picture (data URL, downsized in the browser) shown on the board card.
    image: Mapped[str | None] = mapped_column(Text)
    closed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    stage_entered_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    # Values of the workspace's custom fields, by field key.
    custom: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class Activity(OwnedMixin, Base):
    __tablename__ = "activities"

    type: Mapped[str] = mapped_column(String(20))
    subject: Mapped[str] = mapped_column(String(200))
    body: Mapped[str | None] = mapped_column(Text)
    due_at: Mapped[datetime | None] = mapped_column(UTCDateTime, index=True)
    done: Mapped[bool] = mapped_column(default=False)
    pinned: Mapped[bool] = mapped_column(default=False)
    remind_at: Mapped[datetime | None] = mapped_column(UTCDateTime, index=True)
    # Call log fields (type == "call"), modelled on Close / Aircall call records. `call_direction` is also the direction
    # of a channel message (type == "message").
    call_direction: Mapped[str | None] = mapped_column(String(10))
    call_outcome: Mapped[str | None] = mapped_column(String(20))
    duration_seconds: Mapped[int | None]
    phone: Mapped[str | None] = mapped_column(String(60))
    next_steps: Mapped[str | None] = mapped_column(Text)
    # What came of a completed task (amoCRM asks for it when a task is closed).
    result: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Set when the call was captured by the telephony integration (provider call id is unique per workspace).
    external_id: Mapped[str | None] = mapped_column(String(120), index=True)
    recording_url: Mapped[str | None] = mapped_column(String(500))
    auto_logged: Mapped[bool] = mapped_column(default=False)
    # Messaging channel of a "message" activity (instagram).
    channel: Mapped[str | None] = mapped_column(String(20), nullable=True)
    deal_id: Mapped[str | None] = optional_fk("deals")
    company_id: Mapped[str | None] = optional_fk("companies")
    contact_id: Mapped[str | None] = optional_fk("contacts")
