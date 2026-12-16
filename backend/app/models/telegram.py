from datetime import datetime
from typing import Any

from sqlalchemy import JSON, BigInteger, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, UTCDateTime
from app.models.base import IdMixin, TimestampMixin


class TelegramLeadSettings(IdMixin, TimestampMixin, Base):
    """How the Convers Telegram listener feeds a workspace: on/off, filters, where leads land, and its live status."""

    __tablename__ = "telegram_lead_settings"

    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), unique=True)
    enabled: Mapped[bool] = mapped_column(default=True)
    # Unset: the Instagram card's stage / owner.
    stage_id: Mapped[str | None] = mapped_column(ForeignKey("pipeline_stages.id", ondelete="SET NULL"), nullable=True)
    owner_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    # Round robin: new deals go to these members in turn; the cursor is the index of the next one.
    rotation_user_ids: Mapped[list[Any]] = mapped_column(JSON, default=list)
    rotation_cursor: Mapped[int] = mapped_column(default=0)
    # A lead is taken when it has any of the tags (empty = all), its ad contains `filter_ad`, it has a phone if required,
    # and it was written at or after `since`.
    filter_tags: Mapped[list[Any]] = mapped_column(JSON, default=list)
    filter_ad: Mapped[str | None] = mapped_column(String(200), nullable=True)
    require_phone: Mapped[bool] = mapped_column(default=False)
    since: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    # Written by the listener.
    heartbeat_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    last_lead_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    last_error: Mapped[str | None] = mapped_column(String(500), nullable=True)
    last_error_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    skipped: Mapped[int] = mapped_column(default=0)
    # The newest group message already judged; the listener resumes after it (deleting leads never re-imports them).
    last_message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
