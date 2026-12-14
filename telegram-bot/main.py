"""Telegram guruhdagi lid xabarlarini o'qib CRM'ga tushiruvchi userbot.

Ishga tushirish:
    python main.py                 # birinchi marta: avvalgi barcha lidlar, keyin doimiy tinglash
    python main.py --chats         # guruh ID sini topish uchun chatlar ro'yxati
    python main.py --backfill 50   # oxirgi 50 ta xabarni qayta ishlash (takrorlar o'tkazib yuboriladi)
"""
from __future__ import annotations

import argparse
import asyncio
import logging
from datetime import datetime

from telethon import TelegramClient, events, functions, types
from telethon.tl.custom import Message

from config import settings
from crm import CRMClient, build_payload
from parser import parse_lead
from storage import Storage

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("bot.log", encoding="utf-8")],
)
logging.getLogger("telethon").setLevel(logging.WARNING)
log = logging.getLogger("bot")


def _extract_buttons(msg: Message) -> tuple[str | None, str | None]:
    chat_url = crm_url = None
    for row in msg.buttons or []:
        for btn in row:
            url = getattr(btn, "url", None)
            if not url:
                continue
            label = (btn.text or "").lower()
            if "crm" in label:
                crm_url = url
            elif "chat" in label or "ochish" in label:
                chat_url = url
    return chat_url, crm_url


async def _sender_allowed(msg: Message) -> bool:
    """Oddiy odamlar yozgan xabarlar olinmaydi — faqat bot(lar)."""
    sender = await msg.get_sender()
    if settings.only_bots and not getattr(sender, "bot", False):
        return False
    if settings.source_senders:
        username = (getattr(sender, "username", None) or "").lower()
        return username in settings.source_senders or str(msg.sender_id) in settings.source_senders
    return True


_lock = asyncio.Lock()  # bir vaqtda kelgan bir xil lidlar ikki marta yozilmasligi uchun


async def process_message(client: TelegramClient, msg: Message, crm: CRMClient, db: Storage) -> None:
    text = msg.raw_text or ""
    lead = parse_lead(text)  # faqat "Yangi lid · #lid" xabarlari; hisobot, shikoyat va h.k. -> None
    if lead is None:
        return
    if not await _sender_allowed(msg):
        return

    async with _lock:
        if db.is_done(msg.chat_id, msg.id):
            return
        # Takroriy mijozni CRM o'zi aniqlaydi: ochiq bitimiga eslatma qo'shadi, yangi bitim ochmaydi.
        lead.chat_url, lead.crm_url = _extract_buttons(msg)
        payload = build_payload(lead, chat_id=msg.chat_id, message_id=msg.id, raw_text=text)

        try:
            crm_id = await crm.create_lead(payload)
        except Exception as e:  # noqa: BLE001
            log.error("Lid %s (%s) CRM'ga tushmadi: %s", msg.id, lead.phone, e)
            db.save(msg.chat_id, msg.id, lead.phone, lead.username, "error", error=str(e))
            return

        status = "dry_run" if settings.dry_run else "sent"
        db.save(msg.chat_id, msg.id, lead.phone, lead.username, status, crm_id=crm_id)
    if settings.dry_run:
        log.info("🧪 Lid topildi (DRY_RUN, CRM'ga yuborilmadi): %s %s", lead.phone or lead.telegram, lead.name or lead.username)
    else:
        log.info("✅ Lid yaratildi: %s %s (crm_id=%s)", lead.phone or lead.telegram, lead.name or lead.username, crm_id)

    if settings.react_on_success and not settings.dry_run:
        try:
            await client(functions.messages.SendReactionRequest(
                peer=msg.chat_id, msg_id=msg.id,
                reaction=[types.ReactionEmoji(emoticon="👍")],
            ))
        except Exception as e:  # noqa: BLE001
            log.debug("Reaksiya qo'yilmadi: %s", e)


async def list_chats(client: TelegramClient) -> None:
    async for d in client.iter_dialogs():
        if d.is_group or d.is_channel:
            print(f"{d.id:>16}  {d.name}")


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chats", action="store_true", help="guruhlar ro'yxatini chiqarish")
    ap.add_argument("--backfill", type=int, default=0, help="oxirgi N xabarni qayta ishlash")
    ap.add_argument("--from", dest="from_date", metavar="'DD.MM.YYYY HH:MM'",
                    help="shu vaqtdan (shu vaqt ham kiradi) hozirgacha bo'lgan xabarlarni qayta ishlash")
    args = ap.parse_args()

    if not settings.api_id or not settings.api_hash:
        raise SystemExit("TG_API_ID va TG_API_HASH .env faylida ko'rsatilmagan (https://my.telegram.org)")

    client = TelegramClient(settings.session, settings.api_id, settings.api_hash)
    await client.start()  # birinchi marta telefon raqam va kodni so'raydi

    if args.chats:
        await list_chats(client)
        await client.disconnect()
        return

    if settings.source_chat is None:
        raise SystemExit("SOURCE_CHAT .env faylida ko'rsatilmagan (python main.py --chats bilan toping)")
    if not settings.dry_run and not settings.crm_api_url:
        raise SystemExit("CRM_API_URL ko'rsatilmagan (yoki test uchun DRY_RUN=true qiling)")

    try:
        chat = await client.get_entity(settings.source_chat)
    except ValueError:
        await client.get_dialogs()  # entity keshini to'ldirish
        chat = await client.get_entity(settings.source_chat)
    crm = CRMClient()
    db = Storage(settings.db_path)
    # Qaysi xabargacha o'qilganini eslab qolish (test va haqiqiy rejim alohida)
    state_key = f"last_id:{chat.id}:{'dry' if settings.dry_run else 'live'}"

    async def handle(m: Message) -> None:
        await process_message(client, m, crm, db)
        db.set_last_id(state_key, m.id)

    # Yangi xabarlarni darhol tinglash (eski xabarlar o'qilayotgan paytda kelganlari ham yo'qolmaydi)
    @client.on(events.NewMessage(chats=chat))
    async def on_new(event: events.NewMessage.Event) -> None:
        await handle(event.message)

    if args.from_date:
        try:
            # Kompyuterning mahalliy vaqti (Toshkent) deb olinadi
            since = datetime.strptime(args.from_date.strip(), "%d.%m.%Y %H:%M").astimezone()
        except ValueError:
            raise SystemExit("--from formati: \"11.12.2026 18:14\"")
        log.info("%s dan hozirgacha bo'lgan xabarlar qayta ishlanmoqda...", args.from_date)
        count = 0
        async for m in client.iter_messages(chat, offset_date=since, reverse=True):
            await handle(m)
            count += 1
        log.info("%s ta xabar tekshirildi", count)
    elif args.backfill:
        log.info("Oxirgi %s ta xabar qayta ishlanmoqda...", args.backfill)
        msgs = [m async for m in client.iter_messages(chat, limit=args.backfill)]
        for m in reversed(msgs):
            await handle(m)
    else:
        # Birinchi ishga tushirishda guruhning butun tarixi (avvaldan bor lidlar), keyin esa bot o'chiq turgan
        # paytda kelganlari olinadi. CRM bir xabarni ikki marta yaratmaydi, shuning uchun qayta o'qish xavfsiz.
        last_id = db.get_last_id(state_key)
        count = 0
        async for m in client.iter_messages(chat, min_id=last_id or 0, reverse=True):
            await handle(m)
            count += 1
        if last_id is None:
            log.info("Birinchi ishga tushirish: guruh tarixidagi %s ta xabar tekshirildi", count)
        else:
            log.info("Bot o'chiq paytida kelgan %s ta xabar tekshirildi", count)

    log.info("Tinglanmoqda: %s (DRY_RUN=%s)", getattr(chat, "title", chat), settings.dry_run)
    try:
        await client.run_until_disconnected()
    finally:
        await crm.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("Bot to'xtatildi")
