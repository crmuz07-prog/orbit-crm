"""Takroriy yuborishning oldini olish uchun SQLite."""
import sqlite3
from datetime import datetime


class Storage:
    def __init__(self, path: str) -> None:
        self.db = sqlite3.connect(path)
        self.db.execute(
            """CREATE TABLE IF NOT EXISTS leads (
                chat_id INTEGER NOT NULL,
                message_id INTEGER NOT NULL,
                phone TEXT,
                username TEXT,
                status TEXT NOT NULL,
                crm_id TEXT,
                error TEXT,
                created_at TEXT NOT NULL,
                PRIMARY KEY (chat_id, message_id)
            )"""
        )
        cols = {r[1] for r in self.db.execute("PRAGMA table_info(leads)")}
        if "username" not in cols:
            self.db.execute("ALTER TABLE leads ADD COLUMN username TEXT")
        self.db.execute("CREATE TABLE IF NOT EXISTS state (key TEXT PRIMARY KEY, value TEXT)")
        # DRY_RUN paytidagi yozuvlar haqiqiy yuborilgan hisoblanmaydi
        self.db.execute("UPDATE leads SET status='dry_run' WHERE crm_id='dry-run' AND status='sent'")
        self.db.execute("CREATE INDEX IF NOT EXISTS ix_leads_phone ON leads(phone)")
        self.db.execute("CREATE INDEX IF NOT EXISTS ix_leads_username ON leads(username)")
        self.db.commit()

    def is_done(self, chat_id: int, message_id: int) -> bool:
        row = self.db.execute(
            "SELECT status FROM leads WHERE chat_id=? AND message_id=?", (chat_id, message_id)
        ).fetchone()
        return bool(row) and row[0] in ("sent", "duplicate")

    def get_last_id(self, key: str) -> int | None:
        row = self.db.execute("SELECT value FROM state WHERE key=?", (key,)).fetchone()
        return int(row[0]) if row else None

    def set_last_id(self, key: str, message_id: int) -> None:
        current = self.get_last_id(key)
        if current is None or message_id > current:
            self.db.execute(
                "INSERT INTO state (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, str(message_id)),
            )
            self.db.commit()

    def save(self, chat_id: int, message_id: int, phone: str | None, username: str | None,
             status: str, crm_id: str | None = None, error: str | None = None) -> None:
        self.db.execute(
            """INSERT INTO leads (chat_id, message_id, phone, username, status, crm_id, error, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(chat_id, message_id) DO UPDATE SET
                 status=excluded.status, crm_id=excluded.crm_id, error=excluded.error""",
            (chat_id, message_id, phone, username, status, crm_id, error, datetime.now().isoformat()),
        )
        self.db.commit()
