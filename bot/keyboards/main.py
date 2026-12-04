from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)
from bot.i18n import language_codes, language_flag, language_name, text
from bot.config.settings import settings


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
                KeyboardButton(text=text(language, "command_language")),
                KeyboardButton(text=text(language, "command_vpn")),
            ],
            [
                KeyboardButton(text=text(language, "command_donate")),
                KeyboardButton(text=text(language, "command_admin_message")),
            ],
            [
                KeyboardButton(text=text(language, "command_help")),
            ],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


def moderator_user_keyboard(language: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=text(language, "command_language")),
                KeyboardButton(text=text(language, "command_vpn")),
            ],
            [
                KeyboardButton(text=text(language, "command_donate")),
                KeyboardButton(text=text(language, "command_admin_message")),
            ],
            [
                KeyboardButton(text=text(language, "role_moderator")),
                KeyboardButton(text=text(language, "command_help")),
            ],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


def moderator_command_keyboard(language: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=text(language, "stats_users_button")),
                KeyboardButton(text=text(language, "stats_donations_button")),
            ],
            [
                KeyboardButton(text=text(language, "stats_3xui_button")),
            ],
            [
                KeyboardButton(text=text(language, "role_user")),
            ],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


def admin_user_keyboard(language: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=text(language, "command_language")),
                KeyboardButton(text=text(language, "command_vpn")),
            ],
            [
                KeyboardButton(text=text(language, "command_donate")),
                KeyboardButton(text=text(language, "command_admin_message")),
            ],
            [
                KeyboardButton(text=text(language, "role_admin")),
                KeyboardButton(text=text(language, "command_help")),
            ],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


def admin_command_keyboard(language: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=text(language, "stats_users_button")),
                KeyboardButton(text=text(language, "stats_donations_button")),
            ],
            [
                KeyboardButton(text=text(language, "stats_3xui_button")),
                KeyboardButton(text=text(language, "command_system")),
            ],
            [
                KeyboardButton(text=text(language, "admin_extension_requests")),
            ],
            [
                KeyboardButton(text=text(language, "role_user")),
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
        rows.append([KeyboardButton(text=label)])
    return ReplyKeyboardMarkup(
        keyboard=rows,
        resize_keyboard=True,
        is_persistent=True,
    )


def donate_keyboard(language: str) -> InlineKeyboardMarkup:
    amounts = settings.donation_amounts
    buttons = [
        InlineKeyboardButton(
            text=f"⭐ {amount}",
            callback_data=f"donate_{amount}_stars",
        )
        for amount in amounts
    ]
    return InlineKeyboardMarkup(
        inline_keyboard=[
            buttons[:2],
            buttons[2:],
        ]
    )


def vpn_extension_keyboard(language: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=text(language, "vpn_request_extension"),
                    callback_data="vpn_request_extension",
                )
            ]
        ]
    )


def vpn_reissue_keyboard(language: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=text(language, "vpn_request_reissue"),
                    callback_data="vpn_request_reissue",
                )
            ]
        ]
    )


def vpn_extension_admin_keyboard(request_id: int) -> InlineKeyboardMarkup:
    expand_buttons = [
        InlineKeyboardButton(
            text=f"Добавить {hours} ч.",
            callback_data=f"vpn_extend_{hours}:{request_id}",
        )
        for hours in settings.xui_expand_hours
    ]
    rows = [
        expand_buttons[index:index + 2]
        for index in range(0, len(expand_buttons), 2)
    ]
    rows.append([
        InlineKeyboardButton(
            text="Decline",
            callback_data=f"vpn_decline:{request_id}",
        )
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def vpn_reissue_admin_keyboard(request_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Перевыпустить",
                    callback_data=f"vpn_reissue_approve:{request_id}",
                ),
                InlineKeyboardButton(
                    text="Отклонить",
                    callback_data=f"vpn_reissue_decline:{request_id}",
                ),
            ]
        ]
    )


def vpn_recreate_keyboard(language: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=text(language, "vpn_recreate_yes"),
                    callback_data="vpn_recreate_yes",
                ),
                InlineKeyboardButton(
                    text=text(language, "vpn_recreate_no"),
                    callback_data="vpn_recreate_no",
                ),
            ]
        ]
    )


def vpn_extension_requests_keyboard(
    request_buttons: list[tuple[str, int]],
) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=(
                        f"{'Продление' if request_type == 'extension' else 'Перевыпуск'} "
                        f"#{request_id}"
                    ),
                    callback_data=(
                        f"vpn_open_request:{request_type}:{request_id}"
                    ),
                )
            ]
            for request_type, request_id in request_buttons
        ]
    )


def privileged_command_keyboard(language: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=text(language, "command_language")),
                KeyboardButton(text=text(language, "command_vpn")),
            ],
            [
                KeyboardButton(text=text(language, "command_donate")),
                KeyboardButton(text=text(language, "command_admin_message")),
            ],
            [
                KeyboardButton(text=text(language, "command_system")),
                KeyboardButton(text=text(language, "command_users")),
            ],
            [
                KeyboardButton(text=text(language, "command_stats")),
            ],
            [
                KeyboardButton(text=text(language, "command_help")),
            ],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )