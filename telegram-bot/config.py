import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def _chat(value: str):
    value = value.strip()
    if value.lstrip("-").isdigit():
        return int(value)
    return value  # @username yoki invite link


@dataclass(frozen=True)
class Settings:
    api_id: int = int(os.getenv("TG_API_ID", "0"))
    api_hash: str = os.getenv("TG_API_HASH", "")
    session: str = os.getenv("TG_SESSION", "crm_userbot")
    source_chat: object = _chat(os.getenv("SOURCE_CHAT", "")) if os.getenv("SOURCE_CHAT") else None
    # Faqat shu bot(lar) xabarlarini olish (vergul bilan, bo'sh bo'lsa hammasi)
    source_senders: tuple[str, ...] = tuple(
        s.strip().lstrip("@").lower() for s in os.getenv("SOURCE_SENDERS", "").split(",") if s.strip()
    )

    only_bots: bool = _bool("ONLY_BOTS", True)

    crm_api_url: str = os.getenv("CRM_API_URL", "")
    crm_api_token: str = os.getenv("CRM_API_TOKEN", "")
    crm_auth_header: str = os.getenv("CRM_AUTH_HEADER", "Authorization")
    crm_auth_scheme: str = os.getenv("CRM_AUTH_SCHEME", "Bearer")
    crm_retries: int = int(os.getenv("CRM_RETRIES", "3"))

    dry_run: bool = _bool("DRY_RUN", False)
    react_on_success: bool = _bool("REACT_ON_SUCCESS", False)
    db_path: str = os.getenv("DB_PATH", "leads.db")


settings = Settings()
