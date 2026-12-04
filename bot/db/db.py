import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path


class Database:
    def __init__(self, database_path: str, vpn_duration_days: int = 7):
        self.database_path = Path(database_path)
        self.vpn_duration_days = vpn_duration_days

    def initialize(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    telegram_id INTEGER PRIMARY KEY,
                    first_name TEXT,
                    last_name TEXT,
                    username TEXT,
                    registered_at TEXT NOT NULL,
                    language TEXT NOT NULL,
                    active_role TEXT NOT NULL DEFAULT 'user'
                )
                """
            )
            user_columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(users)").fetchall()
            }
            if "username" not in user_columns:
                connection.execute("ALTER TABLE users ADD COLUMN username TEXT")
            if "active_role" not in user_columns:
                connection.execute(
                    "ALTER TABLE users "
                    "ADD COLUMN active_role TEXT NOT NULL DEFAULT 'user'"
                )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS vpn_registrations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telegram_id INTEGER NOT NULL,
                    xui_inbound_id INTEGER NOT NULL,
                    xui_client_id TEXT NOT NULL,
                    qr_payload TEXT NOT NULL,
                    qr_image_path TEXT NOT NULL,
                    issued_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL DEFAULT '',
                    deleted_from_xui INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY (telegram_id) REFERENCES users(telegram_id)
                )
                """
            )
            vpn_columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(vpn_registrations)"
                ).fetchall()
            }
            if "expires_at" not in vpn_columns:
                connection.execute(
                    "ALTER TABLE vpn_registrations "
                    "ADD COLUMN expires_at TEXT NOT NULL DEFAULT ''"
                )
            if "deleted_from_xui" not in vpn_columns:
                connection.execute(
                    "ALTER TABLE vpn_registrations "
                    "ADD COLUMN deleted_from_xui INTEGER NOT NULL DEFAULT 0"
                )
            legacy_rows = connection.execute(
                """
                SELECT id, issued_at
                FROM vpn_registrations
                WHERE expires_at = ''
                """
            ).fetchall()
            for legacy_row in legacy_rows:
                try:
                    issued_at = datetime.strptime(
                        legacy_row["issued_at"],
                        "%Y-%m-%d %H:%M:%S UTC",
                    ).replace(tzinfo=timezone.utc)
                except (TypeError, ValueError):
                    continue
                expires_at = (
                    issued_at
                    + timedelta(days=self.vpn_duration_days)
                ).strftime(
                    "%Y-%m-%d %H:%M:%S UTC"
                )
                connection.execute(
                    "UPDATE vpn_registrations SET expires_at = ? WHERE id = ?",
                    (expires_at, legacy_row["id"]),
                )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS user_visits (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telegram_id INTEGER NOT NULL,
                    first_name TEXT,
                    last_name TEXT,
                    username TEXT,
                    visited_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS vpn_limit_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telegram_id INTEGER NOT NULL,
                    xui_client_id TEXT NOT NULL,
                    xui_inbound_id INTEGER,
                    used_bytes INTEGER NOT NULL DEFAULT 0,
                    limit_bytes INTEGER NOT NULL DEFAULT 0,
                    reason TEXT NOT NULL,
                    detected_at TEXT NOT NULL,
                    deleted_from_xui INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS support_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telegram_id INTEGER NOT NULL,
                    first_name TEXT,
                    last_name TEXT,
                    username TEXT,
                    message TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (telegram_id) REFERENCES users(telegram_id)
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS vpn_extension_requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telegram_id INTEGER NOT NULL,
                    vpn_registration_id INTEGER NOT NULL,
                    xui_client_id TEXT NOT NULL,
                    requested_at TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    handled_at TEXT NOT NULL DEFAULT '',
                    handled_by INTEGER,
                    admin_chat_id INTEGER,
                    admin_message_id INTEGER,
                    FOREIGN KEY (telegram_id) REFERENCES users(telegram_id),
                    FOREIGN KEY (vpn_registration_id) REFERENCES vpn_registrations(id)
                )
                """
            )
            extension_columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(vpn_extension_requests)"
                ).fetchall()
            }
            if "admin_chat_id" not in extension_columns:
                connection.execute(
                    "ALTER TABLE vpn_extension_requests "
                    "ADD COLUMN admin_chat_id INTEGER"
                )
            if "admin_message_id" not in extension_columns:
                connection.execute(
                    "ALTER TABLE vpn_extension_requests "
                    "ADD COLUMN admin_message_id INTEGER"
                )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS vpn_reissue_requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telegram_id INTEGER NOT NULL,
                    vpn_registration_id INTEGER NOT NULL,
                    xui_client_id TEXT NOT NULL,
                    requested_at TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    handled_at TEXT NOT NULL DEFAULT '',
                    handled_by INTEGER,
                    admin_chat_id INTEGER,
                    admin_message_id INTEGER,
                    FOREIGN KEY (telegram_id) REFERENCES users(telegram_id),
                    FOREIGN KEY (vpn_registration_id) REFERENCES vpn_registrations(id)
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS donations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telegram_id INTEGER NOT NULL,
                    stars INTEGER NOT NULL,
                    telegram_payment_charge_id TEXT NOT NULL UNIQUE,
                    provider_payment_charge_id TEXT NOT NULL DEFAULT '',
                    currency TEXT NOT NULL,
                    total_amount INTEGER NOT NULL,
                    invoice_payload TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (telegram_id) REFERENCES users(telegram_id)
                )
                """
            )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_vpn_registrations_telegram_id
                ON vpn_registrations(telegram_id)
                """
            )
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_support_messages_telegram_id
                ON support_messages(telegram_id)
                """
            )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def save_user(
        self,
        telegram_id: int,
        first_name: str | None,
        last_name: str | None,
        username: str | None,
        registered_at: str,
        language: str,
    ) -> dict:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO users (
                    telegram_id,
                    first_name,
                    last_name,
                    username,
                    registered_at,
                    language
                ) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(telegram_id) DO UPDATE SET
                    first_name = excluded.first_name,
                    last_name = excluded.last_name,
                    username = excluded.username,
                    language = excluded.language
                """,
                (
                    telegram_id,
                    first_name,
                    last_name,
                    username,
                    registered_at,
                    language,
                ),
            )
            row = connection.execute(
                "SELECT * FROM users WHERE telegram_id = ?",
                (telegram_id,),
            ).fetchone()

        return dict(row)

    def save_vpn_registration(
        self,
        telegram_id: int,
        xui_inbound_id: int,
        xui_client_id: str,
        qr_payload: str,
        qr_image_path: str,
        issued_at: str,
        expires_at: str,
    ) -> dict:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO vpn_registrations (
                    telegram_id,
                    xui_inbound_id,
                    xui_client_id,
                    qr_payload,
                    qr_image_path,
                    issued_at,
                    expires_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    telegram_id,
                    xui_inbound_id,
                    xui_client_id,
                    qr_payload,
                    qr_image_path,
                    issued_at,
                    expires_at,
                ),
            )
            row = connection.execute(
                "SELECT * FROM vpn_registrations WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()

        return dict(row)

    def save_support_message(
        self,
        telegram_id: int,
        first_name: str | None,
        last_name: str | None,
        username: str | None,
        message: str,
        created_at: str,
    ) -> dict:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO support_messages (
                    telegram_id,
                    first_name,
                    last_name,
                    username,
                    message,
                    created_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    telegram_id,
                    first_name,
                    last_name,
                    username,
                    message,
                    created_at,
                ),
            )
            row = connection.execute(
                "SELECT * FROM support_messages WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()
        return dict(row)

    def save_donation(
        self,
        telegram_id: int,
        stars: int,
        telegram_payment_charge_id: str,
        provider_payment_charge_id: str,
        currency: str,
        total_amount: int,
        invoice_payload: str,
        created_at: str,
    ) -> dict | None:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT OR IGNORE INTO donations (
                    telegram_id,
                    stars,
                    telegram_payment_charge_id,
                    provider_payment_charge_id,
                    currency,
                    total_amount,
                    invoice_payload,
                    created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    telegram_id,
                    stars,
                    telegram_payment_charge_id,
                    provider_payment_charge_id,
                    currency,
                    total_amount,
                    invoice_payload,
                    created_at,
                ),
            )
            if cursor.rowcount == 0:
                row = connection.execute(
                    """
                    SELECT * FROM donations
                    WHERE telegram_payment_charge_id = ?
                    """,
                    (telegram_payment_charge_id,),
                ).fetchone()
                return dict(row) if row else None
            row = connection.execute(
                "SELECT * FROM donations WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()
        return dict(row)