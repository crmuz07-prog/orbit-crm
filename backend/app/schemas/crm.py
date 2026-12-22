import re
from datetime import date, datetime
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, Field

from app.core.phones import normalize_phone
from app.schemas.base import RowRead, Schema, partial
from app.schemas.fields import CustomValue

StageColor = Literal["slate", "blue", "violet", "amber", "orange", "emerald", "rose"]
Lifecycle = Literal["lead", "prospect", "customer", "churned"]
Priority = Literal["low", "medium", "high"]
ActivityType = Literal["note", "call", "email", "meeting", "task", "message"]
CallDirection = Literal["outbound", "inbound"]
CallOutcome = Literal["connected", "no_answer", "voicemail", "busy", "wrong_number"]

Name = Field(min_length=1, max_length=200)


def web_url(value: str | None) -> str | None:
    """Links people click or play (call recordings) must be web addresses — never `javascript:` or `data:`."""
    if value and not value.lower().startswith(("https://", "http://")):
        raise ValueError("Must be an http(s) address")
    return value


WebUrl = Annotated[str | None, AfterValidator(web_url)]

IMAGE_PREFIXES = ("data:image/png;base64,", "data:image/jpeg;base64,", "data:image/webp;base64,")
IMAGE_MAX = 200_000


def inline_image(value: str | None) -> str | None:
    """A small picture stored inline (the browser downsizes it first); raster types only — SVG can carry script."""
    if value and (not value.startswith(IMAGE_PREFIXES) or len(value) > IMAGE_MAX):
        raise ValueError("Must be a PNG, JPEG or WebP image under 200 KB")
    return value


InlineImage = Annotated[str | None, AfterValidator(inline_image)]


def contact_phone(value: str | None) -> str | None:
    """Blank clears the phone; anything else is stored in its canonical form or refused."""
    if not value or not value.strip():
        return None
    if (phone := normalize_phone(value)) is None:
        raise ValueError("Must be a phone number (7-15 digits)")
    return phone


Phone = Annotated[str | None, AfterValidator(contact_phone)]

HANDLE = re.compile(r"^[A-Za-z0-9_.]{1,100}$")


def social_handle(value: str | None) -> str | None:
    """"@name", "name" or a t.me / instagram.com link → "name"; blank → None."""
    text = (value or "").strip().rstrip("/")
    if not text:
        return None
    handle = text.rsplit("/", 1)[-1].split("?", 1)[0].lstrip("@")
    if not HANDLE.match(handle):
        raise ValueError("Use a Telegram / Instagram username")
    return handle


Handle = Annotated[str | None, AfterValidator(social_handle)]


class StageIn(Schema):
    pipeline_id: str
    name: str = Name
    position: int = 0
    probability: int = Field(default=0, ge=0, le=100)
    is_won: bool = False
    is_lost: bool = False
    color: StageColor = "slate"
    description: str | None = Field(default=None, max_length=500)
    max_days: int | None = Field(default=None, ge=1, le=365)
    remind_days: int | None = Field(default=None, ge=1, le=365)
    remind_time: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    asks_result: bool = False


class CompanyIn(Schema):
    owner_id: str | None = None
    name: str = Name
    domain: str | None = None
    industry: str | None = None
    employees: str | None = None
    country: str | None = None
    city: str | None = None
    annual_revenue: float | None = Field(default=None, ge=0)
    lifecycle: Lifecycle = "lead"
    description: str | None = None
    stage_id: str | None = None
    telegram: Handle = None
    instagram: Handle = None
    lost_reason: str | None = Field(default=None, max_length=1000)
    lead_status: Literal["good", "bad"] | None = None
    reject_reason: str | None = Field(default=None, max_length=120)
    custom: dict[str, Any] = Field(default_factory=dict)


class ContactIn(Schema):
    owner_id: str | None = None
    company_id: str | None = None
    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = ""
    email: str | None = None
    phone: Phone = None
    title: str | None = None


class DealIn(Schema):
    owner_id: str | None = None
    title: str = Name
    company_id: str | None = None
    contact_id: str | None = None
    stage_id: str
    amount: float = Field(default=0, ge=0)
    currency: str = Field(default="UZS", min_length=3, max_length=3)
    volume_kg: float | None = Field(default=None, ge=0)
    price_per_kg: float | None = Field(default=None, ge=0)
    size: str | None = Field(default=None, max_length=60)
    thickness: str | None = Field(default=None, max_length=120)
    expected_close_date: date | None = None
    priority: Priority = "medium"
    source: str | None = None
    lost_reason: str | None = None
    image: InlineImage = None
    custom: dict[str, CustomValue] = Field(default_factory=dict)


class ActivityIn(Schema):
    owner_id: str | None = None
    type: ActivityType
    subject: str = Name
    body: str | None = None
    due_at: datetime | None = None
    done: bool = False
    pinned: bool = False
    remind_at: datetime | None = None
    call_direction: CallDirection | None = None
    call_outcome: CallOutcome | None = None
    duration_seconds: int | None = Field(default=None, ge=0)
    phone: str | None = None
    next_steps: str | None = None
    result: str | None = Field(default=None, max_length=2000)
    recording_url: WebUrl = None
    deal_id: str | None = None
    company_id: str | None = None
    contact_id: str | None = None


StagePatch = partial(StageIn, "StagePatch")
CompanyPatch = partial(CompanyIn, "CompanyPatch")
ContactPatch = partial(ContactIn, "ContactPatch")
DealPatch = partial(DealIn, "DealPatch")
ActivityPatch = partial(ActivityIn, "ActivityPatch")


class StageOut(StageIn, RowRead):
    pass


class CompanyOut(CompanyIn, RowRead):
    pass


class ContactOut(ContactIn, RowRead):
    # Set by the Instagram integration; read-only here.
    instagram_id: str | None = None
    instagram_username: str | None = None


class DealOut(DealIn, RowRead):
    closed_at: datetime | None
    stage_entered_at: datetime | None = None


class ActivityOut(ActivityIn, RowRead):
    external_id: str | None = None
    auto_logged: bool = False
    channel: str | None = None
