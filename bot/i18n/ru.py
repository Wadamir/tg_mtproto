LANGUAGE_CODE = "ru"
LANGUAGE_NAME = "Русский"
LANGUAGE_FLAG = "🇷🇺"

MESSAGES = {
    "language_flag": LANGUAGE_FLAG,
    "language_name": LANGUAGE_NAME,
    "language_prompt": "Привет! Выберите язык:\n\nHello! Choose your language:",
    "language_ru": "Русский",
    "language_en": "Английский",
    "language_saved": (
        "Данные сохранены:\n\n"
        "ID: <code>{telegram_id}</code>\n"
        "Имя: {first_name}\n"
        "Фамилия: {last_name}\n"
        "Дата регистрации: {registered_at}\n"
        "Язык: {selected_language}"
    ),
    "not_specified": "Не указано",
    "choose_language_first": "Сначала выберите язык командой /start.",
    "vpn_register_error": "Не удалось зарегистрировать VPN. Повторите попытку позже.",
    "invalid_command": "Неверная команда.",
    "invalid_language": "Неверный язык.",
    "welcome_back": "С возвращением, {name}.",
    "available_commands": (
        "Доступные команды:\n"
        "/register — получить QR-код для подключения VPN\n"
        "/status — узнать, сколько ещё действует VPN"
    ),
    "admin_available_commands": (
        "Команды администратора/модератора:\n"
        "/system — загрузка сервера\n"
        "/users — зарегистрированные пользователи\n"
        "/stats — статистика бота"
    ),
    "vpn_status_none": "Вы ещё не получали конфигурацию VPN.",
    "vpn_status_expired": "Конфигурация VPN, выданная {issued_at}, закончилась.",
    "vpn_status": (
        "Конфигурация VPN действует.\n"
        "Истекает: {expires_at}\n"
        "Осталось: {days} дн., {hours} ч."
    ),
    "vpn_issued": (
        "Конфигурация VPN выдана\n\n"
        "Telegram ID: <code>{telegram_id}</code>\n"
        "Выдана: {issued_at}\n"
        "Inbound ID: {inbound_id}\n"
        "Client ID: <code>{client_id}</code>"
    ),
    "admin_access_denied": "Для этой команды нужны права администратора.",
    "admin_system": (
        "Состояние сервера:\n"
        "CPU: {cpu_percent}% ({cpu_count} ядр.)\n"
        "Средняя нагрузка: {load1} / {load5} / {load15}\n"
        "Аптайм: {uptime}\n"
        "Память: {memory_used} / {memory_total} МБ ({memory_percent}%)\n"
        "Диск: {disk_used} / {disk_total} ГБ, свободно {disk_free} ГБ ({disk_percent}% занято)"
    ),
    "admin_users_empty": "Зарегистрированных пользователей нет.",
    "admin_users_title": "Зарегистрированные пользователи: {count}",
    "admin_vpn_expired": "истек",
    "admin_vpn_remaining": "ещё {days} дн. {hours} ч.",
    "admin_user_row": (
        "ID: <code>{telegram_id}</code>\n"
        "Имя: {name}\n"
        "Регистрация: {registered_at}\n"
        "Язык: {language}\n"
        "VPN выдан: {issued_at}\n"
        "VPN истекает: {expires_at}\n"
        "Статус: {status}"
    ),
    "admin_stats": (
        "Статистика бота:\n"
        "Зарегистрировано пользователей: {total_users}\n"
        "Регистраций сегодня: {registered_today}\n"
        "Всего выдачи VPN: {total_registrations}\n"
        "Пользователей с активным VPN: {active_users}\n"
        "Активных выдачи VPN: {active_vpn}\n"
        "Всего входов /start: {total_visits}\n"
        "Входов сегодня: {visits_today}"
    ),
}
