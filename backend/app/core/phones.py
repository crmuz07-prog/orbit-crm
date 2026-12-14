"""One stored form for phone numbers (E.164: "+998901234567"), so lists, search, matching and tel: links agree."""

import re

UZ_CODE = "998"
# A bare national number in Uzbekistan (operator code + subscriber).
UZ_NATIONAL = 9
MIN_DIGITS, MAX_DIGITS = 7, 15


def phone_digits(raw: str | None) -> str:
    return re.sub(r"\D", "", raw or "")


def normalize_phone(raw: str | None) -> str | None:
    """"90 123-45-67" / "998901234567" / "+998 90 123 45 67" → "+998901234567"; None when it cannot be a phone."""
    digits = phone_digits(raw)
    if not MIN_DIGITS <= len(digits) <= MAX_DIGITS:
        return None
    return f"+{UZ_CODE}{digits}" if len(digits) == UZ_NATIONAL else f"+{digits}"
