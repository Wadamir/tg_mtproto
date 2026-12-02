from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from bot.i18n import text


def language_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=text("ru", "language_ru"), callback_data="language_ru"),
                InlineKeyboardButton(text=text("en", "language_en"), callback_data="language_en"),
            ]
        ]
    )