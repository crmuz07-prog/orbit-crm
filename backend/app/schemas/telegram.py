from datetime import datetime

from pydantic import Field

from app.schemas.base import Schema

Tag = Field(min_length=1, max_length=60)


class TelegramSettingsPatch(Schema):
    enabled: bool | None = None
    stage_id: str | None = None
    owner_id: str | None = None
    rotation_user_ids: list[str] | None = Field(default=None, max_length=50)
    filter_tags: list[str] | None = Field(default=None, max_length=20)
    filter_ad: str | None = Field(default=None, max_length=200)
    require_phone: bool | None = None
    since: datetime | None = None


class TelegramSettingsOut(Schema):
    enabled: bool
    stage_id: str | None
    owner_id: str | None
    rotation_user_ids: list[str]
    filter_tags: list[str]
    filter_ad: str | None
    require_phone: bool
    since: datetime | None
    # Status: the server has the Telegram secrets for this workspace; it checked in within the last two beats.
    server_ready: bool
    connected: bool
    heartbeat_at: datetime | None
    last_lead_at: datetime | None
    last_error: str | None
    last_error_at: datetime | None
    skipped: int
    leads_today: int
    # For a bot run outside the server (POST /api/instagram/bot-leads with this Bearer token).
    bot_path: str
    bot_token: str


class PurgeIn(Schema):
    stage_id: str


class PurgeOut(Schema):
    count: int
