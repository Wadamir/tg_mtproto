import unittest
from unittest.mock import AsyncMock

from aiogram.exceptions import TelegramNetworkError
from aiogram.methods import GetMe

from bot.utils.telegram_retry import retry_telegram_call


class TelegramRetryTests(unittest.IsolatedAsyncioTestCase):
    async def test_returns_action_result_after_success(self):
        action = AsyncMock(return_value="sent")

        result = await retry_telegram_call(action)

        self.assertEqual(result, "sent")
        action.assert_awaited_once_with()

    async def test_reraises_last_network_error(self):
        error = TelegramNetworkError(GetMe(), "network unavailable")
        action = AsyncMock(side_effect=error)

        with self.assertRaises(TelegramNetworkError) as raised:
            await retry_telegram_call(action, retries=2, delay=0)

        self.assertIs(raised.exception, error)
        self.assertEqual(action.await_count, 2)

    async def test_rejects_non_positive_retries(self):
        action = AsyncMock()

        with self.assertRaisesRegex(ValueError, "retries must be at least 1"):
            await retry_telegram_call(action, retries=0)

        action.assert_not_awaited()
