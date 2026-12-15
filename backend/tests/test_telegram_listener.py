"""The in-API Telegram listener: Convers messages become leads, resume position comes from the CRM itself."""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.services.telegram_leads import sink
from app.services.telegram_leads.listener import LeadReader
from app.services.telegram_leads.parser import parse_lead
from tests.conftest import Headers, db_session
from tests.test_telegram_rules import deal_mode

CHAT = -1005292639967
LEAD = """🔔 Yangi lid · #lid

👤 @dunya__atelier · Asal poyonova · Instagram
📞 +998971062345
📣 Reklama: inomarka hayda
💬 Reyter paketlari haqida so'radi.
🕐 13.12.2026 20:43

ПАКЕТЫ | УПАКОВКА"""


@dataclass
class Sender:
    bot: bool = True
    username: str = "leadconversobot"


@dataclass
class Message:
    id: int
    raw_text: str = LEAD
    chat_id: int = CHAT
    sender: Sender = field(default_factory=Sender)
    sender_id: int = 42

    async def get_sender(self) -> Sender:
        return self.sender


def reader(client: TestClient, auth: Headers, **overrides: object) -> LeadReader:
    token = client.get("/api/instagram", headers=auth).json()["bot_token"]
    return LeadReader(Settings(tg_leads_token=token, **overrides), sessions=db_session)  # type: ignore[arg-type]


def test_a_convers_message_becomes_a_deal_once(client: TestClient, auth: Headers) -> None:
    deal_mode(client, auth)
    lead_reader = reader(client, auth)
    assert asyncio.run(lead_reader.handle(Message(id=7))) is True
    assert asyncio.run(lead_reader.handle(Message(id=7))) is False
    deals = [d for d in client.get("/api/deals", headers=auth).json() if d["title"] == "Instagram · Asal poyonova"]
    assert len(deals) == 1


def test_people_and_other_bots_are_ignored(client: TestClient, auth: Headers) -> None:
    lead_reader = reader(client, auth, tg_source_senders="@leadconversobot")
    assert asyncio.run(lead_reader.handle(Message(id=1, sender=Sender(bot=False)))) is False
    assert asyncio.run(lead_reader.handle(Message(id=2, sender=Sender(username="otherbot")))) is False
    assert asyncio.run(lead_reader.handle(Message(id=3, raw_text="Kunlik hisobot"))) is False


def test_resume_position_is_the_newest_stored_message(client: TestClient, auth: Headers) -> None:
    lead_reader = reader(client, auth)
    token = lead_reader.settings.tg_leads_token
    assert sink.last_seen(db_session, token, CHAT) == 0
    for message_id in (9, 120, 31):
        asyncio.run(lead_reader.handle(Message(id=message_id)))
    assert sink.last_seen(db_session, token, CHAT) == 120
    assert sink.last_seen(db_session, token, -100777) == 0


def test_convers_time_is_uzbekistan_time() -> None:
    lead = parse_lead(LEAD)
    assert lead is not None
    when = sink.payload(lead, CHAT, 1).time
    assert when is not None and when.astimezone(timezone.utc) == datetime(2026, 12, 13, 15, 43, tzinfo=timezone.utc)


def test_the_listener_is_off_unless_configured() -> None:
    assert not Settings().telegram_enabled
    assert Settings(tg_api_id=1, tg_api_hash="h", tg_session="s", tg_source_chat="-100", tg_leads_token="t").telegram_enabled


def test_heartbeat_reports_on_off_and_keeps_the_error(client: TestClient, auth: Headers) -> None:
    token = reader(client, auth).settings.tg_leads_token
    assert sink.beat(db_session, token) is True
    client.patch("/api/telegram/settings", headers=auth, json={"enabled": False})
    assert sink.beat(db_session, token, "FloodWaitError: wait 30 seconds") is False
    status = client.get("/api/telegram/settings", headers=auth).json()
    assert status["last_error"].startswith("FloodWaitError") and status["heartbeat_at"] and status["connected"] is False
