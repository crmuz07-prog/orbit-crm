"""Orbit CRM bilan integratsiya: POST /api/instagram/bot-leads (Bearer token — Sozlamalar → Instagram → Telegram bot).

CRM bir xabarni ikki marta yaratmaydi (`external_id`), takroriy murojaat ochiq bitimga eslatma bo'lib tushadi.
"""
from __future__ import annotations

import asyncio
import json
import logging

import httpx

from config import settings
from parser import Lead

log = logging.getLogger("crm")


def build_payload(lead: Lead, *, chat_id: int, message_id: int, raw_text: str) -> dict:
    """Lid -> Orbit `BotLeadIn`. Vaqt kompyuterning mahalliy (Toshkent) vaqti deb olinadi."""
    return {
        "external_id": f"tg:{chat_id}:{message_id}",
        "instagram_username": lead.username,
        "name": lead.name,
        "phone": lead.phone,
        "telegram_username": lead.telegram,
        "comment": lead.comment,
        "ad": lead.ad,
        "tags": lead.tags,
        "time": lead.lead_time.astimezone().isoformat() if lead.lead_time else None,
    }


class CRMClient:
    def __init__(self) -> None:
        headers = {"Content-Type": "application/json"}
        if settings.crm_api_token:
            value = f"{settings.crm_auth_scheme} {settings.crm_api_token}".strip()
            headers[settings.crm_auth_header] = value
        self._client = httpx.AsyncClient(headers=headers, timeout=20)

    async def create_lead(self, payload: dict) -> str | None:
        """Lid yaratadi. Muvaffaqiyatli bo'lsa CRM javobidagi id (bo'lsa) qaytaradi."""
        if settings.dry_run:
            log.info("DRY_RUN: CRM'ga yuborilmadi:\n%s", json.dumps(payload, ensure_ascii=False, indent=2))
            return "dry-run"

        last_exc: Exception | None = None
        for attempt in range(1, settings.crm_retries + 1):
            try:
                r = await self._client.post(settings.crm_api_url, json=payload)
                if r.status_code < 300:
                    try:
                        data = r.json()
                    except ValueError:
                        data = {}
                    lead_id = data.get("id") if isinstance(data, dict) else None
                    if lead_id is None and isinstance(data, dict) and isinstance(data.get("data"), dict):
                        lead_id = data["data"].get("id")
                    return str(lead_id) if lead_id is not None else "ok"
                if 400 <= r.status_code < 500 and r.status_code != 429:
                    # Qayta urinishdan foyda yo'q
                    raise RuntimeError(f"CRM {r.status_code}: {r.text[:500]}")
                last_exc = RuntimeError(f"CRM {r.status_code}: {r.text[:500]}")
            except httpx.HTTPError as e:
                last_exc = e
            log.warning("CRM urinish %s/%s muvaffaqiyatsiz: %s", attempt, settings.crm_retries, last_exc)
            await asyncio.sleep(2 ** attempt)
        raise RuntimeError(f"CRM'ga yuborib bo'lmadi: {last_exc}")

    async def close(self) -> None:
        await self._client.aclose()
