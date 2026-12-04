import asyncio
import logging
import unittest
from unittest.mock import AsyncMock

from bot.utils.log_handlers import TelegramAdminLogHandler


class TelegramAdminLogHandlerTests(unittest.IsolatedAsyncioTestCase):
    async def test_emit_deduplicates_and_redacts_secrets(self):
        handler = TelegramAdminLogHandler(
            bot=AsyncMock(),
            admin_id=123,
            queue_maxsize=10,
            dedupe_seconds=300,
        )
        record = logging.LogRecord(
            "bot.test",
            logging.ERROR,
            __file__,
            10,
            "XUI_API_TOKEN=secret-token",
            (),
            None,
        )

        handler.emit(record)
        handler.emit(record)

        message = handler.queue.get_nowait()
        self.assertIn("🚨", message)
        self.assertIn("[REDACTED]", message)
        self.assertTrue(handler.queue.empty())

    async def test_queue_drops_overflow_safely(self):
        handler = TelegramAdminLogHandler(
            bot=AsyncMock(),
            admin_id=123,
            queue_maxsize=1,
            dedupe_seconds=0,
        )
        first = logging.LogRecord(
            "bot.test",
            logging.WARNING,
            __file__,
            1,
            "first",
            (),
            None,
        )
        second = logging.LogRecord(
            "bot.test",
            logging.WARNING,
            __file__,
            2,
            "second",
            (),
            None,
        )

        handler.emit(first)
        handler.emit(second)

        self.assertEqual(handler.queue.qsize(), 1)
