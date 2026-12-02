import sqlite3
from pathlib import Path


class Database:
    def __init__(self, database_path: str):
        self.database_path = Path(database_path)

    def initialize(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    telegram_id INTEGER PRIMARY KEY,
                    first_name TEXT,
                    last_name TEXT,
                    registered_at TEXT NOT NULL,
                    language TEXT NOT NULL
                )
                """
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

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def save_user(
        self,
        telegram_id: int,
        first_name: str | None,
        last_name: str | None,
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
                    registered_at,
                    language
                ) VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(telegram_id) DO UPDATE SET
                    first_name = excluded.first_name,
                    last_name = excluded.last_name,
                    language = excluded.language
                """,
                (telegram_id, first_name, last_name, registered_at, language),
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
                    issued_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    telegram_id,
                    xui_inbound_id,
                    xui_client_id,
                    qr_payload,
                    qr_image_path,
                    issued_at,
                ),
            )
            row = connection.execute(
                "SELECT * FROM vpn_registrations WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()

        return dict(row)