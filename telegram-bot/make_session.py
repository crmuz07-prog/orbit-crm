"""Prepares the Render secrets for the Telegram lead listener (backend/app/services/telegram_leads).

Reads this folder's .env and the signed-in session file (crm_userbot.session) and writes `render.env`: the TG_*
variables to paste into Render → orbit-crm-api → Environment ("Add from .env"). Nothing is printed: the session string
gives full access to the Telegram account. After the server runs it, do not start a local copy of the bot with the same
session — one login used from two places at once can be revoked by Telegram.

    .venv/bin/python make_session.py
"""

import asyncio
import os
from pathlib import Path

from dotenv import dotenv_values
from telethon import TelegramClient
from telethon.sessions import StringSession

HERE = Path(__file__).parent
OUT = HERE / "render.env"


async def session_string(api_id: int, api_hash: str, name: str) -> tuple[str, str]:
    client = TelegramClient(str(HERE / name), api_id, api_hash)
    await client.connect()
    try:
        if not await client.is_user_authorized():
            raise SystemExit("The session is not signed in: run `.venv/bin/python -m telethon` login first (see README).")
        me = await client.get_me()
        return StringSession.save(client.session), f"{me.first_name or ''} (@{me.username})"
    finally:
        await client.disconnect()


def main() -> None:
    env = dotenv_values(HERE / ".env")
    api_id, api_hash = int(env.get("TG_API_ID") or 0), env.get("TG_API_HASH") or ""
    if not api_id or not api_hash:
        raise SystemExit("TG_API_ID / TG_API_HASH are missing in .env")
    session, account = asyncio.run(session_string(api_id, api_hash, env.get("TG_SESSION") or "crm_userbot"))
    values = {
        "TG_API_ID": str(api_id), "TG_API_HASH": api_hash, "TG_SESSION": session,
        "TG_SOURCE_CHAT": env.get("SOURCE_CHAT") or "", "TG_SOURCE_SENDERS": env.get("SOURCE_SENDERS") or "",
        "TG_LEADS_TOKEN": env.get("CRM_API_TOKEN") or "",
    }
    missing = [k for k, v in values.items() if not v and k != "TG_SOURCE_SENDERS"]
    OUT.write_text("".join(f"{k}={v}\n" for k, v in values.items()), encoding="utf-8")
    os.chmod(OUT, 0o600)
    print(f"Wrote {OUT.name} for {account}." + (f" Missing: {', '.join(missing)}" if missing else ""))


if __name__ == "__main__":
    main()
