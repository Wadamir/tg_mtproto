import asyncio
import logging
import unittest
from unittest.mock import AsyncMock

from bot.utils.log_handlers import TelegramAdminLogHandler


class TelegramAdminLogHandlerTests(unittest.IsolatedAsyncioTestCase):
    async def test_flush_queue_waits_until_message_is_sent(self):
        sent = asyncio.Event()

        async def send_message(**kwargs):
            await asyncio.sleep(0.01)
            sent.set()

        bot = AsyncMock()
        bot.send_message.side_effect = send_message
        handler = TelegramAdminLogHandler(
            bot=bot,
            admin_id=123,
            dedupe_seconds=0,
        )
        task = handler.start()
        record = logging.LogRecord(
            "bot.main",
            logging.CRITICAL,
            __file__,
            1,
            "startup failed",
            (),
            None,
        )
        handler.emit(record)

        await handler.flush_queue(timeout=1.0)
        task.cancel()

        self.assertTrue(sent.is_set())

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

        message = handler.queue.get_nowait().text
        self.assertIn("🚨", message)
        self.assertIn("[REDACTED]", message)
        self.assertTrue(handler.queue.empty())

    async def test_emit_truncates_raw_message_without_unclosed_html(self):
        handler = TelegramAdminLogHandler(
            bot=AsyncMock(),
            admin_id=123,
            dedupe_seconds=0,
            max_length=400,
        )
        record = logging.LogRecord(
            "bot.test",
            logging.ERROR,
            __file__,
            10,
            "x" * 5000,
            (),
            None,
        )

        handler.emit(record)
        message = handler.queue.get_nowait().text

        self.assertLessEqual(len(message), 400)
        self.assertTrue(message.endswith("</pre>"))

    async def test_network_timeout_requeues_message_for_retry(self):
        bot = AsyncMock()
        bot.send_message = AsyncMock(
            side_effect=[asyncio.TimeoutError(), None]
        )
        handler = TelegramAdminLogHandler(
            bot=bot,
            admin_id=123,
            dedupe_seconds=0,
            send_interval_seconds=0.01,
        )
        task = handler.start()
        record = logging.LogRecord(
            "bot.test",
            logging.ERROR,
            __file__,
            10,
            "retry this log",
            (),
            None,
        )
        handler.emit(record)

        await asyncio.sleep(1.2)
        task.cancel()

        self.assertGreaterEqual(bot.send_message.await_count, 2)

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
