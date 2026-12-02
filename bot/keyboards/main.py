from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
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


def command_keyboard(language: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=text(language, "command_help"),
                    callback_data="command_help",
                ),
                InlineKeyboardButton(
                    text=text(language, "command_qr"),
                    callback_data="command_qr",
                ),
            ]
        ]
    )


def role_keyboard(
    language: str,
    active_role: str,
    roles: list[str],
) -> InlineKeyboardMarkup:
    buttons = []
    for role in roles:
        label = text(language, f"role_{role}")
        if role == active_role:
            label = f"• {label}"
        buttons.append(
            InlineKeyboardButton(
                text=label,
                callback_data=f"role_{role}",
            )
        )
    return InlineKeyboardMarkup(inline_keyboard=[buttons])


def privileged_command_keyboard(language: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=text(language, "command_help"),
                    callback_data="command_help",
                ),
                InlineKeyboardButton(
                    text=text(language, "command_qr"),
                    callback_data="command_qr",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=text(language, "command_system"),
                    callback_data="command_system",
                ),
                InlineKeyboardButton(
                    text=text(language, "command_users"),
                    callback_data="command_users",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=text(language, "command_stats"),
                    callback_data="command_stats",
                )
            ],
        ]
    )