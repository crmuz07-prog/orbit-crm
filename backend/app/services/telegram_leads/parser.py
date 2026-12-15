"""Convers Leads xabarlarini parse qilish.

Kutilayotgan format:
    🔔 Yangi lid · #lid

    👤 @jalolov_sodiq_sh · Sodiq jalolov · Instagram
    📞 +998772598057
    📣 Reklama: inomarka hayda          (ixtiyoriy)
    💬 Oziq ovqat paketlari narxini so'radi ...
    🕐 13.12.2026 20:21

    ПАКЕТЫ | УПАКОВКА | ПЛЕНКА
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict
from datetime import datetime

# Faqat "🔔 Yangi lid · #lid" sarlavhali xabarlar lid hisoblanadi.
# "Mijoz bog'lanishingizni kutmoqda", "Operator kerak · #shikoyat", "Kunlik hisobot" va h.k. olinmaydi.
LEAD_HEADER = re.compile(r"^\W*yangi\s+lid\b|#lid\b", re.IGNORECASE)

# Har bir qator boshidagi emoji bo'yicha maydon aniqlanadi
PREFIXES = {
    "user": ("👤",),
    "phone": ("📞", "☎", "📱"),
    "telegram": ("✈",),
    "ad": ("📣", "📢"),
    "comment": ("💬",),
    "time": ("🕐", "🕑", "🕒", "🕓", "🕔", "🕕", "🕖", "🕗", "🕘", "🕙", "🕚", "🕛", "⏰", "🕰", "⌚"),
    "header": ("🔔",),
}

SEP = re.compile(r"\s+[·•|]\s+")
DATE_RE = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{4})\s+(\d{1,2}):(\d{2})")


@dataclass
class Lead:
    username: str | None = None
    name: str | None = None
    source: str | None = None
    phone: str | None = None
    telegram: str | None = None
    ad: str | None = None
    comment: str | None = None
    lead_time: datetime | None = None
    tags: list[str] = field(default_factory=list)
    chat_url: str | None = None
    crm_url: str | None = None

    def to_dict(self) -> dict:
        d = asdict(self)
        d["lead_time"] = self.lead_time.isoformat() if self.lead_time else None
        return d


def _detect(line: str) -> tuple[str | None, str]:
    s = line.strip()
    for key, emojis in PREFIXES.items():
        for e in emojis:
            if s.startswith(e):
                rest = s[len(e):].lstrip("️").strip()
                return key, rest
    return None, s


def _normalize_phone(raw: str) -> str:
    digits = re.sub(r"[^\d+]", "", raw)
    if digits and not digits.startswith("+"):
        if len(digits) == 9:  # 901234567 -> +998901234567
            digits = "998" + digits
        digits = "+" + digits
    return digits


KNOWN_SOURCES = {"instagram", "telegram", "facebook", "whatsapp", "tiktok", "sayt", "website"}


def _parse_user(rest: str, lead: Lead) -> None:
    parts = [p.strip() for p in SEP.split(rest) if p.strip()]
    if parts and parts[0].startswith("@"):
        lead.username = parts.pop(0).lstrip("@")
    # Oxirgi qism manba (Instagram). Ism bo'lmasa ham "Instagram" ism bo'lib qolmasin.
    if parts and (len(parts) >= 2 or parts[-1].lower() in KNOWN_SOURCES):
        lead.source = parts.pop()
    if parts:
        lead.name = " · ".join(parts)


def is_lead_message(text: str | None) -> bool:
    if not text or "👤" not in text:
        return False
    first_line = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
    return bool(LEAD_HEADER.search(first_line))


def parse_lead(text: str) -> Lead | None:
    if not text or not is_lead_message(text):
        return None

    lead = Lead()
    current: str | None = None  # ko'p qatorli maydonlar uchun (comment, ad)

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            current = None
            continue
        key, rest = _detect(line)

        if key == "header":
            current = None
        elif key == "user":
            _parse_user(rest, lead)
            current = None
        elif key == "phone":
            lead.phone = _normalize_phone(rest)
            current = None
        elif key == "telegram":
            lead.telegram = rest.split()[0].lstrip("@") if rest else None
            current = None
        elif key == "ad":
            lead.ad = re.sub(r"^reklama\s*:\s*", "", rest, flags=re.IGNORECASE)
            current = "ad"
        elif key == "comment":
            lead.comment = rest
            current = "comment"
        elif key == "time":
            m = DATE_RE.search(rest)
            if m:
                d, mo, y, h, mi = map(int, m.groups())
                try:
                    lead.lead_time = datetime(y, mo, d, h, mi)
                except ValueError:
                    pass
            current = None
        elif current == "comment":
            lead.comment = f"{lead.comment}\n{line}"
        elif current == "ad":
            lead.ad = f"{lead.ad}\n{line}"
        else:
            # Emojisiz qator: teglar (ПАКЕТЫ | УПАКОВКА | ПЛЕНКА)
            tags = [t.strip() for t in line.split("|") if t.strip()]
            lead.tags.extend(tags)

    if not (lead.phone or lead.username):
        return None
    if lead.comment:
        # Manba bot ba'zan qator ko'chishini matn sifatida "\n" deb yuboradi
        lead.comment = lead.comment.replace("\\n", "\n").strip()
    return lead
