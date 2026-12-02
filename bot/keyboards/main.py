from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from bot.i18n import language_codes, language_flag, language_name


def language_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        InlineKeyboardButton(
            text=f"{language_flag(code)} {language_name(code)}",
            callback_data=f"language_{code}",
        )
        for code in language_codes()
    ]
    return InlineKeyboardMarkup(
        inline_keyboard=[buttons]
    )