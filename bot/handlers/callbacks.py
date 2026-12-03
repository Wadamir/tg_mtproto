from datetime import datetime, timezone
from html import escape

from aiogram import F, Router
from aiogram.types import CallbackQuery, LabeledPrice, Message, PreCheckoutQuery

from bot.repositories.user_repository import UserRepository
from bot.i18n import language_codes, text
from bot.config.settings import settings
from bot.keyboards.main import (
    admin_command_keyboard,
    admin_user_keyboard,
    command_keyboard,
    moderator_command_keyboard,
    moderator_user_keyboard,
    privileged_command_keyboard,
    role_keyboard,
)


router = Router()

DONATION_AMOUNTS = {
    "donate_10_stars": 10,
    "donate_100_stars": 100,
    "donate_300_stars": 300,
    "donate_500_stars": 500,
}


def _available_roles(telegram_id: int) -> list[str]:
    roles = ["user"]
    if telegram_id in settings.bot_moderator_ids:
        roles.append("moderator")
    if settings.bot_admin_id == telegram_id:
        roles.append("admin")
    return roles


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
    await callback.message.answer(
        confirmation,
        reply_markup=(
            admin_command_keyboard(language)
            if active_role == "admin"
            and callback.from_user.id == settings.bot_admin_id
            else moderator_command_keyboard(language)
            if active_role == "moderator"
            else admin_user_keyboard(language)
            if callback.from_user.id == settings.bot_admin_id
            else moderator_user_keyboard(language)
            if callback.from_user.id in settings.bot_moderator_ids
            else command_keyboard(language)
        ),
    )
    if callback.from_user.id == settings.bot_admin_id:
        await callback.message.answer(
            text(language, "role_switch_title"),
            reply_markup=role_keyboard(
                language,
                active_role,
                _available_roles(callback.from_user.id),
            ),
        )
    await callback.answer()


@router.callback_query(F.data.in_(DONATION_AMOUNTS))
async def handle_donate(
    callback: CallbackQuery,
    user_repository: UserRepository,
) -> None:
    if callback.from_user is None or callback.message is None:
        await callback.answer()
        return

    user = user_repository.get(callback.from_user.id)
    if user is None:
        await callback.answer(text("en", "choose_language_first"), show_alert=True)
        return

    callback_key = callback.data
    stars = DONATION_AMOUNTS.get(callback_key)
    if stars is None:
        await callback.answer(text(user["language"], "invalid_command"))
        return

    await callback.message.answer_invoice(
        title=text(user["language"], "donate_title"),
        description=text(user["language"], "donate_description"),
        payload=f"donate:{callback.from_user.id}:{stars}",
        currency="XTR",
        prices=[
            LabeledPrice(
                label=text(user["language"], callback_key),
                amount=stars,
            )
        ],
    )
    await callback.answer()


@router.pre_checkout_query()
async def handle_pre_checkout(
    pre_checkout_query: PreCheckoutQuery,
) -> None:
    parts = pre_checkout_query.invoice_payload.split(":")
    valid = (
        len(parts) == 3
        and parts[0] == "donate"
        and parts[1].isdigit()
        and int(parts[1]) == pre_checkout_query.from_user.id
        and parts[2].isdigit()
        and int(parts[2]) in DONATION_AMOUNTS.values()
    )
    await pre_checkout_query.answer(ok=valid)


@router.message(F.successful_payment)
async def handle_successful_payment(
    message: Message,
    user_repository: UserRepository,
) -> None:
    payment = message.successful_payment
    parts = payment.invoice_payload.split(":")
    if (
        len(parts) != 3
        or parts[0] != "donate"
        or not parts[1].isdigit()
        or not parts[2].isdigit()
        or int(parts[1]) != message.from_user.id
        or int(parts[2]) not in DONATION_AMOUNTS.values()
    ):
        return

    stars = int(parts[2])
    created_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    try:
        saved = user_repository.save_donation(
            telegram_id=message.from_user.id,
            stars=stars,
            telegram_payment_charge_id=payment.telegram_payment_charge_id,
            provider_payment_charge_id=payment.provider_payment_charge_id or "",
            currency=payment.currency,
            total_amount=payment.total_amount,
            invoice_payload=payment.invoice_payload,
            created_at=created_at,
        )
    except ValueError:
        return

    if saved is not None:
        user = user_repository.get(message.from_user.id)
        language = user["language"] if user else "en"
        await message.answer(text(language, "donation_saved", stars=stars))
