from datetime import datetime, timezone
from html import escape

from aiogram import F, Router
from aiogram.types import BufferedInputFile, CallbackQuery

from bot.repositories.user_repository import UserRepository
from bot.i18n import language_codes, text
from bot.config.settings import settings
from bot.keyboards.main import (
    command_keyboard,
    privileged_command_keyboard,
    role_keyboard,
)
from bot.admin.commands import (
    handle_admin_stats,
    handle_admin_system,
    handle_admin_users,
)
from bot.admin.access import is_privileged
from bot.user.commands import handle_register, handle_status


router = Router()


def _available_roles(telegram_id: int) -> list[str]:
    roles = ["user"]
    if telegram_id in settings.bot_moderator_ids:
        roles.append("moderator")
    if settings.bot_admin_id == telegram_id:
        roles.append("admin")
    return roles


@router.callback_query(F.data.startswith("role_"))
async def handle_role_switch(
    callback: CallbackQuery,
    user_repository: UserRepository,
) -> None:
    if callback.from_user is None:
        await callback.answer()
        return

    role = callback.data.removeprefix("role_")
    available_roles = _available_roles(callback.from_user.id)
    if role not in available_roles:
        await callback.answer(text("en", "admin_access_denied"))
        return

    user_repository.set_active_role(callback.from_user.id, role)
    user = user_repository.get(callback.from_user.id)
    language = user["language"] if user else "en"
    await callback.answer(
        text(
            language,
            "role_changed",
            role=text(language, f"role_{role}"),
        )
    )
    await callback.message.edit_text(
        text(language, "role_changed", role=text(language, f"role_{role}")),
        reply_markup=role_keyboard(
            language,
            role,
            _available_roles(callback.from_user.id),
        ),
    )
    await callback.message.answer(
        text(
            language,
            "mode_buttons_title",
        ),
        reply_markup=(
            command_keyboard(language)
            if role == "user"
            else privileged_command_keyboard(language)
        ),
    )


@router.callback_query(F.data.in_((
    "command_help",
    "command_qr",
    "command_register",
    "command_status",
    "command_system",
    "command_users",
    "command_stats",
)))
async def handle_command_button(
    callback: CallbackQuery,
    user_repository: UserRepository,
) -> None:
    if callback.from_user is None:
        await callback.answer()
        return

    user = user_repository.get(callback.from_user.id)
    if user is None:
        await callback.answer(text("en", "choose_language_first"))
        return

    if callback.data == "command_help":
        await callback.message.answer(text(user["language"], "vpn_help"))
    elif callback.data == "command_qr":
        registration = user_repository.latest_vpn_registration(callback.from_user.id)
        if registration and registration["qr_image_path"]:
            try:
                with open(registration["qr_image_path"], "rb") as qr_file:
                    image = BufferedInputFile(qr_file.read(), filename="vpn-qr.png")
                await callback.message.answer_photo(photo=image)
            except FileNotFoundError:
                await handle_register(callback.message, user_repository)
        else:
            await handle_register(callback.message, user_repository)
    elif callback.data == "command_register":
        await handle_register(callback.message, user_repository)
    elif callback.data == "command_status":
        await handle_status(callback.message, user_repository)
    elif callback.data in ("command_system", "command_users", "command_stats"):
        if not is_privileged(callback.message):
            await callback.answer(text("en", "admin_access_denied"))
            return
        active_role = user.get("active_role", "user")
        if active_role not in ("admin", "moderator"):
            await callback.answer(text("en", "admin_access_denied"))
            return
        required_role = active_role
        if callback.data == "command_system":
            await handle_admin_system(
                callback.message,
                user_repository,
                required_role=required_role,
            )
        elif callback.data == "command_users":
            await handle_admin_users(
                callback.message,
                user_repository,
                required_role=required_role,
            )
        else:
            await handle_admin_stats(
                callback.message,
                user_repository,
                required_role=required_role,
            )
    await callback.answer()


@router.callback_query(F.data.startswith("language_"))
async def handle_language(
    callback: CallbackQuery,
    user_repository: UserRepository,
) -> None:
    if callback.from_user is None:
        await callback.answer()
        return

    language = callback.data.removeprefix("language_")
    if language not in language_codes():
        await callback.answer(text("en", "invalid_language"))
        return
    registered_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    user = user_repository.save(
        telegram_id=callback.from_user.id,
        first_name=callback.from_user.first_name,
        last_name=callback.from_user.last_name,
        username=callback.from_user.username,
        registered_at=registered_at,
        language=language,
    )

    parts = [
        escape(part)
        for part in (user["first_name"], user["last_name"])
        if part
    ]
    if parts:
        name = " ".join(parts)
    elif callback.from_user.username:
        name = f"@{escape(callback.from_user.username)}"
    else:
        name = str(callback.from_user.id)

    confirmation = text(
        language,
        "hello",
        name=name,
        selected_language=text(language, "language_name"),
    )
    if (
        settings.bot_admin_id == callback.from_user.id
        or callback.from_user.id in settings.bot_moderator_ids
    ):
        confirmation += "\n\n" + text(language, "admin_available_commands")

    active_role = user.get("active_role", "user")
    await callback.message.edit_text(
        confirmation,
        reply_markup=(
            privileged_command_keyboard(language)
            if active_role in ("admin", "moderator")
            else command_keyboard(language)
        ),
    )
    if _available_roles(callback.from_user.id) != ["user"]:
        await callback.message.answer(
            text(language, "role_switch_title"),
            reply_markup=role_keyboard(
                language,
                active_role,
                _available_roles(callback.from_user.id),
            ),
        )
    await callback.answer()