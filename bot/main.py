import asyncio
import logging
import aiohttp
from aiogram.exceptions import TelegramNetworkError

from bot.config.settings import settings
from bot.setup import setup_bot
from bot.services.xui import XUIServiceError
from bot.utils.log_handlers import TelegramAdminLogHandler
from bot.workers.client_limits import run_client_limit_worker

logging.basicConfig(level=logging.INFO)
BACKGROUND_TASKS: set[asyncio.Task] = set()


def _retain_background_task(task: asyncio.Task) -> None:
    BACKGROUND_TASKS.add(task)
    task.add_done_callback(BACKGROUND_TASKS.discard)


async def main():
    logger = logging.getLogger(__name__)
    bot = None
    dp = None
    xui = None
    tg_log_handler: TelegramAdminLogHandler | None = None
    logger.info("Application configuration loaded [success]")
    logger.info("3X-UI Access URL configured: %s [success]", settings.xui_access_url)

    try:
        bot, dp = setup_bot()
        xui = dp.workflow_data["xui_service"]
        database = dp.workflow_data["database"]
        await asyncio.to_thread(database.initialize)
        logger.info("Database initialized at %s [success]", settings.db_path)

        if settings.telegram_log_enabled:
            log_admin_id = (
                settings.telegram_log_admin_id
                or settings.bot_admin_id
            )
            if log_admin_id is not None:
                tg_log_handler = TelegramAdminLogHandler(
                    bot=bot,
                    admin_id=log_admin_id,
                    queue_maxsize=settings.telegram_log_queue_max,
                    dedupe_seconds=settings.telegram_log_dedupe_seconds,
                    max_length=settings.telegram_log_max_length,
                    send_interval_seconds=(
                        settings.telegram_log_send_interval_seconds
                    ),
                )
                tg_log_handler.setLevel(
                    getattr(logging, settings.telegram_log_level)
                )
                tg_log_handler.setFormatter(
                    logging.Formatter(
                        "%(asctime)s - %(levelname)s - %(message)s"
                    )
                )
                logging.getLogger().addHandler(tg_log_handler)
                _retain_background_task(tg_log_handler.start())

        try:
            await xui.verify_connection()
        except (XUIServiceError, aiohttp.ClientError, TimeoutError) as exc:
            logger.critical("XUI startup check failed", exc_info=True)
            if tg_log_handler is not None:
                await tg_log_handler.flush_queue(timeout=3.0)
            raise SystemExit(f"3X-UI startup check failed: {exc}") from exc

        logger.info("Bot dispatcher and routers initialized [success]")
        repository = dp.workflow_data["user_repository"]
        limit_worker = asyncio.create_task(
            run_client_limit_worker(
                repository,
                xui=xui,
                interval_seconds=settings.client_limit_interval_seconds,
            ),
            name="3x-ui-client-limit-worker",
        )
        _retain_background_task(limit_worker)
        logger.info("3X-UI client limit worker started [success]")

        logger.info("Starting Telegram polling [success]")
        while True:
            try:
                await dp.start_polling(bot)
                break
            except TelegramNetworkError as exc:
                logger.warning(
                    "Telegram polling network error; retrying in 5 seconds: %s",
                    exc,
                )
                await asyncio.sleep(5)
    finally:
        logger.info("Shutting down application...")
        background_tasks = list(BACKGROUND_TASKS)
        for task in background_tasks:
            if not task.done():
                task.cancel()
        if background_tasks:
            await asyncio.gather(*background_tasks, return_exceptions=True)
        if xui is not None:
            await xui.close()
        if bot is not None:
            await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
