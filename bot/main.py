import asyncio
import logging
import aiohttp
from aiogram.exceptions import TelegramNetworkError

from bot.config.settings import settings
from bot.setup import setup_bot
from bot.services.xui import XUIServiceError
from bot.admin.system import collect_system_metrics
from bot.workers.client_limits import run_client_limit_worker

logging.basicConfig(level=logging.INFO)
BACKGROUND_TASKS: set[asyncio.Task] = set()


def _retain_background_task(task: asyncio.Task) -> None:
    BACKGROUND_TASKS.add(task)
    task.add_done_callback(BACKGROUND_TASKS.discard)


async def system_metrics_sampler() -> None:
    while True:
        try:
            await asyncio.to_thread(collect_system_metrics)
        except Exception as exc:
            logging.getLogger(__name__).warning(
                "System metrics sample failed: %s",
                exc,
            )
        await asyncio.sleep(60)


async def main():
    logger = logging.getLogger(__name__)
    logger.info("Application configuration loaded [success]")
    logger.info("3X-UI Access URL configured: %s [success]", settings.xui_access_url)

    try:
        bot, dp = setup_bot()
        xui = dp.workflow_data["xui_service"]
        await xui.verify_connection()
    except (XUIServiceError, aiohttp.ClientError, TimeoutError) as exc:
        raise SystemExit(f"3X-UI startup check failed: {exc}") from exc

    # Factory method creates initialized bot and dispatcher instances
    logger.info("Bot dispatcher and routers initialized [success]")
    repository = dp.workflow_data["user_repository"]
    xui = dp.workflow_data["xui_service"]
    limit_worker = asyncio.create_task(
        run_client_limit_worker(
            repository,
            xui=xui,
            interval_seconds=settings.client_limit_interval_seconds,
        ),
        name="3x-ui-client-limit-worker",
    )
    _retain_background_task(limit_worker)
    metrics_sampler = asyncio.create_task(
        system_metrics_sampler(),
        name="system-metrics-sampler",
    )
    _retain_background_task(metrics_sampler)
    logger.info("3X-UI client limit worker started [success]")

    # Start long polling
    logger.info("Starting Telegram polling [success]")
    while True:
        try:
            await dp.start_polling(bot)
        except TelegramNetworkError as exc:
            logger.warning(
                "Telegram polling network error; retrying in 5 seconds: %s",
                exc,
            )
            await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(main())
