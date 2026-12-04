import asyncio
import logging
import re
import time
from dataclasses import dataclass
from html import escape

from aiogram import Bot
from aiogram.exceptions import TelegramNetworkError, TelegramRetryAfter


@dataclass(frozen=True)
class _LogQueueItem:
    text: str
    attempts: int = 0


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
        self.queue: asyncio.Queue[_LogQueueItem] = asyncio.Queue(
            maxsize=queue_maxsize
        )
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

        raw_text = (
            f"{record.levelname} in {record.name}\n"
            f"{record.filename}:{record.lineno}\n\n"
            f"{self._redact(message)}"
        )
        raw_limit = max(300, self.max_length - 250)
        truncated = len(raw_text) > raw_limit
        if truncated:
            raw_text = raw_text[:raw_limit - 20] + "\n… [truncated]"

        emoji = "🚨" if record.levelno >= logging.ERROR else "⚠️"
        raw_message = raw_text.split("\n\n", 1)[-1]
        text = (
            f"{emoji} <b>{escape(record.levelname)}</b> "
            f"in <code>{escape(record.name)}</code>\n"
            f"📍 <code>{escape(record.filename)}:{record.lineno}</code>\n\n"
            f"<pre>{escape(raw_message)}</pre>"
        )
        if len(text) > self.max_length:
            text = text[:self.max_length]
            if not text.endswith("</pre>"):
                text = text.rsplit("<pre>", 1)[0] + "<pre>[truncated]</pre>"

        try:
            self.queue.put_nowait(_LogQueueItem(text))
        except asyncio.QueueFull:
            return

    def start(self) -> asyncio.Task:
        if self._worker_task is None or self._worker_task.done():
            self._worker_task = asyncio.create_task(
                self._worker(),
                name="telegram-admin-log-worker",
            )
        return self._worker_task

    async def flush_queue(self, timeout: float = 3.0) -> None:
        try:
            await asyncio.wait_for(
                self.queue.join(),
                timeout=timeout,
            )
        except asyncio.TimeoutError:
            pass

    async def _worker(self) -> None:
        while True:
            item = await self.queue.get()
            try:
                await asyncio.wait_for(
                    self.bot.send_message(
                        chat_id=self.admin_id,
                        text=item.text,
                        parse_mode="HTML",
                    ),
                    timeout=3.0,
                )
            except TelegramRetryAfter as exc:
                if item.attempts < 5:
                    retry_after = max(
                        float(getattr(exc, "retry_after", 1.0)),
                        self.send_interval_seconds,
                    )
                    await asyncio.sleep(retry_after)
                    await self.queue.put(
                        _LogQueueItem(item.text, item.attempts + 1)
                    )
                    self.queue.task_done()
                    continue
                self.queue.task_done()
                continue
            except TelegramNetworkError:
                if item.attempts < 3:
                    await asyncio.sleep(
                        min(1.0 * (2 ** item.attempts), 8.0)
                    )
                    await self.queue.put(
                        _LogQueueItem(item.text, item.attempts + 1)
                    )
                    self.queue.task_done()
                    continue
                self.queue.task_done()
                continue
            except asyncio.TimeoutError:
                if item.attempts < 3:
                    await asyncio.sleep(
                        min(1.0 * (2 ** item.attempts), 8.0)
                    )
                    await self.queue.put(
                        _LogQueueItem(item.text, item.attempts + 1)
                    )
                    self.queue.task_done()
                    continue
                self.queue.task_done()
                continue
            except Exception:
                self.queue.task_done()
                continue
            else:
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
