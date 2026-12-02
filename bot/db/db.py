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