"""Convers → CRM inside the API process. Convers posts each Instagram lead to a Telegram group; a Telegram account in
that group (Telethon user session — bots cannot see other bots' messages) reads it and stores it like the bot endpoint.

Starts only when the `TG_*` settings are set. After a restart it first catches up from the last message already in
the CRM, then follows new messages; errors are logged and retried, never raised into the API.
"""

import asyncio
import logging
from typing import Any

from telethon import TelegramClient, events, utils
from telethon.sessions import StringSession

from app.core.config import Settings, get_settings
from app.core.db import SessionLocal
from app.services.telegram_leads import sink
from app.services.telegram_leads.parser import parse_lead

log = logging.getLogger("telegram_leads")
RETRY_MAX = 300
BEAT = 30  # seconds between heartbeats / on-off checks
LOOKBACK = 200  # messages searched for the newest lead on a first connect


class LeadReader:
    """Turns group messages into CRM leads, one at a time (a catch-up and a live event may carry the same message)."""

    def __init__(self, settings: Settings, sessions: sink.Sessions = SessionLocal) -> None:
        self.settings, self.sessions, self.lock = settings, sessions, asyncio.Lock()
        self.senders = {s.strip().lstrip("@").lower() for s in settings.tg_source_senders.split(",") if s.strip()}

    async def allowed(self, message: Any) -> bool:
        sender = await message.get_sender()
        if self.settings.tg_only_bots and not getattr(sender, "bot", False):
            return False
        username = (getattr(sender, "username", None) or "").lower()
        return not self.senders or username in self.senders or str(message.sender_id) in self.senders

    async def handle(self, message: Any, live: bool = True) -> bool:
        try:
            return await self._judge(message, live)
        finally:
            await asyncio.to_thread(sink.mark, self.sessions, self.settings.tg_leads_token, message.id)

    async def _judge(self, message: Any, live: bool) -> bool:
        lead = parse_lead(message.raw_text or "")
        if lead is None or not await self.allowed(message):
            return False
        async with self.lock:
            try:
                outcome = await asyncio.to_thread(sink.store, self.sessions, self.settings.tg_leads_token, lead, message.chat_id, message.id, live)
            except Exception as error:  # noqa: BLE001 — one bad message must not stop the listener
                log.exception("Telegram: lead %s was not stored", message.id)
                await asyncio.to_thread(sink.beat, self.sessions, self.settings.tg_leads_token, f"{type(error).__name__}: {error}")
                return False
        if outcome.created or outcome.skipped:
            log.info("Telegram: lead %s (%s %s)", outcome.skipped and f"skipped: {outcome.skipped}" or "stored",
                     lead.phone or lead.telegram or "", lead.username or lead.name or "")
        return outcome.created


async def _catch_up(client: TelegramClient, chat: Any, reader: LeadReader, since: int) -> int:
    return sum([await reader.handle(m, live=False) async for m in client.iter_messages(chat, min_id=since, reverse=True)])


async def _latest_only(client: TelegramClient, chat: Any, reader: LeadReader) -> int:
    """First time in this workspace: the group's history stays out — only its newest lead comes in, then new ones."""
    recent = [m async for m in client.iter_messages(chat, limit=LOOKBACK)]
    newest_lead = next((m for m in recent if parse_lead(m.raw_text or "") is not None), None)
    taken = await reader.handle(newest_lead, live=False) if newest_lead else False
    if recent:
        await asyncio.to_thread(sink.mark, reader.sessions, reader.settings.tg_leads_token, recent[0].id)
    return int(taken)


def _chat(value: str) -> int | str:
    return int(value) if value.lstrip("-").isdigit() else value


async def listen(settings: Settings) -> None:
    client = TelegramClient(StringSession(settings.tg_session), settings.tg_api_id, settings.tg_api_hash)
    await client.connect()
    try:
        if not await client.is_user_authorized():
            raise PermissionError("the Telegram session is not signed in (make a new TG_SESSION)")
        await client.get_dialogs()  # fills the entity cache, so a numeric group id resolves
        chat = await client.get_entity(_chat(settings.tg_source_chat))
        reader = LeadReader(settings)
        client.add_event_handler(reader.handle, events.NewMessage(chats=chat))
        since = await asyncio.to_thread(sink.position, SessionLocal, settings.tg_leads_token, utils.get_peer_id(chat))
        caught = await (_latest_only(client, chat, reader) if since is None else _catch_up(client, chat, reader, since))
        log.info("Telegram: listening to %s (caught up %s new leads)", getattr(chat, "title", chat), caught)
        watchdog = asyncio.create_task(_watch(settings, client))
        try:
            await client.run_until_disconnected()  # type: ignore[misc]
        finally:
            watchdog.cancel()
    finally:
        await client.disconnect()  # type: ignore[func-returns-value]


async def _beat(settings: Settings, error: str | None = None) -> bool:
    """Heartbeat for the settings screen; returns whether the bot is switched on (on when the CRM can't be asked)."""
    try:
        return await asyncio.to_thread(sink.beat, SessionLocal, settings.tg_leads_token, error)
    except Exception:  # noqa: BLE001
        log.exception("Telegram: heartbeat failed")
        return True


async def _watch(settings: Settings, client: TelegramClient) -> None:
    """Switching the bot off in the CRM disconnects it within a beat."""
    while await _beat(settings):
        await asyncio.sleep(BEAT)
    log.info("Telegram: switched off in the CRM")
    await client.disconnect()  # type: ignore[func-returns-value]


async def supervise(settings: Settings) -> None:
    await asyncio.sleep(settings.tg_start_delay)
    failures = 0
    while True:
        if not await _beat(settings):
            await asyncio.sleep(BEAT)  # switched off: wait, then catch up from the last stored lead when on again
            continue
        try:
            await listen(settings)
            failures = 0
        except asyncio.CancelledError:
            raise
        except PermissionError as error:
            log.error("Telegram: %s", error)
            await _beat(settings, str(error))
            failures = 10  # a revoked session will not fix itself quickly: retry rarely
        except Exception as error:  # noqa: BLE001
            log.exception("Telegram: listener stopped")
            await _beat(settings, f"{type(error).__name__}: {error}")
            failures += 1
        await asyncio.sleep(min(RETRY_MAX, 5 * 2 ** failures))


def start() -> asyncio.Task[None] | None:
    settings = get_settings()
    return asyncio.create_task(supervise(settings)) if settings.telegram_enabled else None
