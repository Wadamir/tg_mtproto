import asyncio
import logging
import re
import time
from html import escape

from aiogram import Bot


class TelegramAdminLogHandler(logging.Handler):
    def __init__(
        self,
        bot: Bot,
        admin_id: int,
        *,
        queue_maxsize: int = 50,
        dedupe_seconds: int = 300,
        max_length: int = 3900,
        send_interval_seconds: float = 1.0,
    ):
        super().__init__()
        self.bot = bot
        self.admin_id = admin_id
        self.queue: asyncio.Queue[str] = asyncio.Queue(maxsize=queue_maxsize)
        self.dedupe_seconds = dedupe_seconds
        self.max_length = max(400, min(max_length, 3900))
        self.send_interval_seconds = send_interval_seconds
        self._dedupe: dict[str, float] = {}
        self._worker_task: asyncio.Task | None = None

    def emit(self, record: logging.LogRecord) -> None:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return

        message = self.format(record)
        key = f"{record.levelname}:{record.name}:{record.getMessage()}"
        now = time.monotonic()
        previous = self._dedupe.get(key)
        if previous is not None and now - previous < self.dedupe_seconds:
            return
        self._dedupe[key] = now

        if len(self._dedupe) > 500:
            cutoff = now - self.dedupe_seconds
            self._dedupe = {
                dedupe_key: timestamp
                for dedupe_key, timestamp in self._dedupe.items()
                if timestamp >= cutoff
            }

        emoji = "🚨" if record.levelno >= logging.ERROR else "⚠️"
        text = (
            f"{emoji} <b>{escape(record.levelname)}</b> "
            f"in <code>{escape(record.name)}</code>\n"
            f"📍 {escape(record.filename)}:{record.lineno}\n\n"
            f"<pre>{escape(self._redact(message))}</pre>"
        )
        text = text[:self.max_length]
        if len(text) == self.max_length:
            text = text[:-20] + "\n… [truncated]"

        try:
            self.queue.put_nowait(text)
        except asyncio.QueueFull:
            return

    def start(self) -> asyncio.Task:
        if self._worker_task is None or self._worker_task.done():
            self._worker_task = asyncio.create_task(
                self._worker(),
                name="telegram-admin-log-worker",
            )
        return self._worker_task

    async def _worker(self) -> None:
        while True:
            text = await self.queue.get()
            try:
                await self.bot.send_message(
                    chat_id=self.admin_id,
                    text=text,
                    parse_mode="HTML",
                )
            except Exception:
                pass
            finally:
                self.queue.task_done()
            await asyncio.sleep(self.send_interval_seconds)

    @staticmethod
    def _redact(text: str) -> str:
        redacted = text
        redacted = re.sub(
            r"(?i)(bot_token|xui_api_token|api[_-]?token|authorization|password|pwd)\s*[:=]\s*[^\s,;]+",
            lambda match: f"{match.group(1)}=[REDACTED]",
            redacted,
        )
        redacted = re.sub(
            r"(?i)\bbot\s+\d+:[A-Za-z0-9_-]+",
            "bot [REDACTED]",
            redacted,
        )
        redacted = re.sub(
            r"(?i)\bbearer\s+[A-Za-z0-9._~-]+",
            "Bearer [REDACTED]",
            redacted,
        )
        return redacted
