import asyncio
import logging

from aiogram.exceptions import TelegramNetworkError


logger = logging.getLogger(__name__)


async def retry_telegram_call(action, retries: int = 3, delay: float = 1.0):
    if retries < 1:
        raise ValueError("retries must be at least 1")

    last_error = None
    for attempt in range(1, retries + 1):
        try:
            return await action()
        except TelegramNetworkError as exc:
            last_error = exc
            logger.warning(
                "Telegram API network error (attempt %s/%s): %s",
                attempt,
                retries,
                exc,
            )
            if attempt < retries:
                await asyncio.sleep(delay * attempt)
    assert last_error is not None
    raise last_error
