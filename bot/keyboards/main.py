from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)
from bot.i18n import language_codes, language_flag, language_name, text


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


def command_keyboard(language: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=text(language, "command_help")),
                KeyboardButton(text=text(language, "command_qr")),
            ],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


def role_keyboard(
    language: str,
    active_role: str,
    roles: list[str],
) -> ReplyKeyboardMarkup:
    rows = []
    for role in roles:
        label = text(language, f"role_{role}")
        if role == active_role:
            label = f"• {label}"
        rows.append([KeyboardButton(text=label)])
    return ReplyKeyboardMarkup(
        keyboard=rows,
        resize_keyboard=True,
        is_persistent=True,
    )


def privileged_command_keyboard(language: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=text(language, "command_help")),
                KeyboardButton(text=text(language, "command_qr")),
            ],
            [
                KeyboardButton(text=text(language, "command_system")),
                KeyboardButton(text=text(language, "command_users")),
            ],
            [
                KeyboardButton(text=text(language, "command_stats")),
            ],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )