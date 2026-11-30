import asyncio
import logging
from bot.setup import setup_bot

logging.basicConfig(level=logging.INFO)


async def main():
    # Factory method creates initialized bot and dispatcher instances
    bot, dp = setup_bot()

    # Start long polling
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
