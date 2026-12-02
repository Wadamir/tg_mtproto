from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from bot.keyboards.main import language_keyboard


router = Router()


@router.message(CommandStart())
async def handle_start(message: Message) -> None:
    await message.answer(
        "Привет! Выберите язык:\n\n"
        "Hello! Choose your language:",
        reply_markup=language_keyboard(),
    )