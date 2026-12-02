import asyncio
import logging
import aiohttp
from aiogram.exceptions import TelegramNetworkError

from bot.config.settings import settings
from bot.setup import setup_bot
from bot.services.xui import XUIService, XUIServiceError
from bot.workers.client_limits import run_client_limit_worker

logging.basicConfig(level=logging.INFO)


async def main():
    logger = logging.getLogger(__name__)
    logger.info("Application configuration loaded [success]")
    logger.info("3X-UI Access URL configured: %s [success]", settings.xui_access_url)

    xui = XUIService(
        panel_url=settings.xui_panel_url,
        host_header=settings.xui_panel_host_header,
        api_token=settings.xui_api_token,
        username=settings.xui_username,
        password=settings.xui_pwd,
        inbound_id=settings.xui_inbound_id,
        verify_ssl=settings.xui_verify_ssl,
    )
    try:
        await xui.verify_connection()
    except (XUIServiceError, aiohttp.ClientError, TimeoutError) as exc:
        raise SystemExit(f"3X-UI startup check failed: {exc}") from exc

    # Factory method creates initialized bot and dispatcher instances
    bot, dp = setup_bot()
    logger.info("Bot dispatcher and routers initialized [success]")
    repository = dp.workflow_data["user_repository"]
    limit_worker = asyncio.create_task(
        run_client_limit_worker(repository),
        name="3x-ui-client-limit-worker",
    )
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
