import asyncio
import logging
import aiohttp

from bot.config.settings import settings
from bot.setup import setup_bot
from bot.services.xui import XUIService, XUIServiceError

logging.basicConfig(level=logging.INFO)


async def main():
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

    # Start long polling
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
