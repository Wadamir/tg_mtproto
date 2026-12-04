LANGUAGE_CODE = "ru"
LANGUAGE_NAME = "Русский"
LANGUAGE_FLAG = "🇷🇺"

MESSAGES = {
    "language_flag": LANGUAGE_FLAG,
    "language_name": LANGUAGE_NAME,
    "language_prompt": "Привет! Выберите язык:\n\nHello! Choose your language:",
    "language_ru": "Русский",
    "language_en": "Английский",
    "hello": "👋 Привет, {name}! Выбранный язык: {selected_language}.\nЯ твой 🏴‍☠️ пиратский VPN-помощник! Подробнее о том, как использовать VPN, вы можете прочитать в разделе «Помощь»: /help",
    "welcome_back": "👋 С возвращением, {name}!\nЯ твой 🏴‍☠️ пиратский VPN-помощник! Подробнее о том, как использовать VPN, вы можете прочитать в разделе «Помощь»: /help",
    "not_specified": "Не указано",
    "choose_language_first": "Сначала выберите язык командой /start.",
    "vpn_register_error": "Не удалось зарегистрировать VPN. Повторите попытку позже.",
    "invalid_command": "Не понял. Отправьте правильную команду или нажмите /start.",
    "invalid_language": "Неверный язык.",
    "command_help": "📖 Помощь",
    "command_vpn": "🔐 VPN",
    "command_language": "🌐 Язык",
    "command_donate": "⭐ Поддержать",
    "command_admin_message": "✉️ Написать админу",
    "donate_title": "Поддержать проект",
    "donate_description": "Выберите сумму пожертвования.",
    "donate_10_stars": "⭐ 10",
    "donate_100_stars": "⭐ 100",
    "donate_500_stars": "⭐ 500",
    "donate_1000_stars": "⭐ 1000",
    "admin_message_prompt": "Отправьте сообщение для администратора.",
    "admin_message_cancel_hint": "Для отмены отправьте /start.",
    "admin_message_saved": "Сообщение сохранено и отправлено администратору.",
    "admin_message_invalid": "Сообщение должно содержать от 1 до 4000 символов.",
    "admin_message_notification": (
        "Новое сообщение в поддержку\n"
        "От: {name} (ID: <code>{telegram_id}</code>)\n"
        "Username: {username}\n"
        "Время: {created_at}\n\n"
        "{message}"
    ),
    "donation_saved": "Спасибо за пожертвование на {stars} Stars! Мы работаем для вас!",
    "vpn_help": (
        "Как подключить VPN:\n\n"
        "Для удобной настройки рекомендуется Streisand, но можно использовать любое совместимое приложение для VPN.\n\n"
        "1. Установите приложение (Streisand рекомендуется):\n"
        "   Apple iPhone/iPad: https://apps.apple.com/ru/app/streisand/id6450534064\n"
        "   Android: https://play.google.com/store/apps/details?id=app.streisand.vpn\n\n"
        "2. В боте нажмите кнопку <b>VPN</b>.\n"
        "   Бот создаст личную конфигурацию и пришлет QR-код.\n\n"
        "3. Откройте Streisand и разрешите доступ к камере.\n"
        "   Нажмите <b>Сканировать QR-код</b>, <b>Добавить конфигурацию</b> или кнопку <b>+</b>.\n"
        "   Наведите камеру на QR-код в Telegram или сохраните изображение и выберите <b>Импорт QR</b>.\n\n"
        "4. Если появится список профилей, выберите только что добавленный профиль.\n"
        "   Имя можно оставить стандартным или изменить на понятное название.\n\n"
        "5. Нажмите <b>Подключить</b> / <b>Старт</b>.\n"
        "   При первом подключении разрешите Streisand создать VPN-соединение.\n\n"
        "6. Проверьте, что статус стал «Подключено», и оставьте приложение в фоне.\n"
        "   Если конфигурация не запускается, переключитесь на Wi-Fi или мобильные данные и подключитесь снова."
    ),
    "admin_available_commands": (
        "Команды администратора/модератора:\n"
        "/system — загрузка сервера\n"
        "/users — зарегистрированные пользователи\n"
        "/stats — статистика бота"
    ),
    "role_user": "👤 Пользователь",
    "role_moderator": "🛡 Модератор",
    "role_admin": "👑 Администратор",
    "role_changed": "Режим переключен: {role}",
    "role_switch_title": "🔄 Переключить режим:",
    "moderator_stats_button": "📊 Статистика",
    "stats_users_button": "👥 Пользователи",
    "stats_donations_button": "⭐ Донаты",
    "stats_3xui_button": "🌐 3X-UI",
    "mode_buttons_title": "Доступные кнопки:",
    "command_system": "🖥 /system",
    "command_users": "👥 /users",
    "command_stats": "📊 /stats",
    "vpn_status_none": "Вы ещё не получали конфигурацию VPN.",
    "vpn_status_expired": "Конфигурация VPN, выданная {issued_at}, закончилась.",
    "vpn_qr_expired": "Извините, Ваш QR-код уже истек.",
    "vpn_status": (
        "Конфигурация VPN действует.\n"
        "Истекает: {expires_at}\n"
        "Осталось: {days} дн., {hours} ч., {minutes} мин."
    ),
    "vpn_status_long": (
        "Конфигурация VPN действует.\n"
        "Срок истечения — более года."
    ),
    "vpn_usage_short": "Откройте совместимое приложение для VPN (рекомендуется Streisand), импортируйте этот QR-код или конфигурацию, выберите новый профиль и нажмите «Подключить».\n\nПодробнее о том, как использовать VPN, вы можете прочитать в разделе «Помощь»: /help",
    "vpn_help_link": "Подробнее о том, как использовать VPN, вы можете прочитать в разделе «Помощь»: /help",
    "vpn_issued": (
        "Конфигурация VPN выдана\n\n"
        "Выдана: {issued_at}\n"
        "Действует: {duration_days} дн.\n"
        "Истекает: {expires_at}"
    ),
    "vpn_request_extension": "Запросить продление",
    "vpn_extension_sent": "Запрос на продление был отправлен: {requested_at}",
    "vpn_extension_requested": "Запрос на продление отправлен.",
    "vpn_extension_notification": (
        "Запрос на продление QR-кода\n"
        "Пользователь: {name} (ID: <code>{telegram_id}</code>)\n"
        "Username: {username}\n"
        "До истечения QR-кода осталось: {remaining}\n"
        "Запрос отправлен: {requested_at}"
    ),
    "vpn_extension_extended": "QR-код продлён на {hours} ч. Новый срок: {expires_at}",
    "vpn_extension_approved": "Продление на {hours} ч. одобрено.\nНовый срок окончания действия: {expires_at}\nОсталось: {remaining}",
    "vpn_extension_admin_approved": "Продление одобрено: {name} (TG: <code>{telegram_id}</code>)\nНа: {hours} ч.\nНовый срок: {expires_at}",
    "vpn_extension_declined": "Продление QR-кода отклонено администратором.",
    "vpn_extension_declined_wait": "Повторно запросить продление можно будет через {remaining}.",
    "vpn_extension_failed": "Не удалось продлить QR-код. Попробуйте позже.",
    "support_rate_limited": "Отправка сообщений возможна не чаще 1 раза в час. Повторить можно через {remaining}.",
    "vpn_recreate_prompt": "Возможно, ваш QR-код был удалён. Хотите получить новый QR-код?",
    "vpn_recreate_yes": "Да",
    "vpn_recreate_no": "Нет",
    "vpn_recreate_declined": "Вы всегда можете попробовать получить новый QR-код.",
    "admin_access_denied": "Для этой команды нужны права администратора.",
    "admin_system": (
        "Состояние сервера:\n"
        "CPU: {cpu_percent}% ({cpu_count} ядр.)\n"
        "{load_indicator} Нагрузка: 1 мин — {cpu_1_min}% | 1 час — {cpu_1_hour}% | 24 часа — {cpu_24_hours}%\n"
        "Аптайм: {uptime}\n"
        "Память: {memory_used} / {memory_total} МБ ({memory_percent}%)\n"
        "Диск: {disk_used} / {disk_total} ГБ, свободно {disk_free} ГБ ({disk_percent}% занято)"
    ),
    "admin_system_compact": (
        "⚙️ <b>Системная информация</b>\n\n"
        "Аптайм: {uptime}\n"
        "Использование CPU: {cpu_percent}%\n"
        "Использование памяти: {memory_percent}% (Bot RSS: {bot_rss_mb} МБ)\n"
        "Диск: {disk_percent}% занято ({disk_path})"
    ),
    "admin_users_empty": "Зарегистрированных пользователей нет.",
    "admin_users_title": "Зарегистрированные пользователи: {count}",
    "admin_extension_requests": "Запросы на продление",
    "admin_extension_requests_empty": "Нерешённых запросов на продление нет.",
    "admin_vpn_expired": "истек",
    "admin_vpn_remaining": "ещё {days} дн. {hours} ч. {minutes} мин.",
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
        "📊 Статистика бота\n"
        "Пользователей всего: {total_users} / сегодня: {registered_today}\n"
        "Выдано VPN всего: {total_registrations} / сегодня: {registrations_today}\n"
        "Активных VPN: {active_vpn}"
    ),
    "admin_3xui_stats": (
        "🌐 Статистика 3X-UI\n"
        "Inbound: всего {inbound_total}, ID: {inbound_ids}\n"
        "\n"
        "👤 Клиенты 3x-ui\n"
        "{clients}\n"
        "Неактивных клиентов: {inactive_clients}\n"
        "\n"
        "{groups}"
    ),
    "3xui_expired": "истек",
    "3xui_not_tg_client": "Not tg client",
    "3xui_remaining": "ещё {days} дн. {hours} ч.",
    "3xui_clients_empty": "Клиентов нет.",
    "3xui_active_clients_empty": "Активных клиентов нет.",
    "3xui_groups_empty": "Групп нет.",
    "3xui_clients_truncated": "… показано 30 из {total}",
    "admin_3xui_stats_unavailable": "Статистика 3X-UI временно недоступна.",
    "moderator_stats": (
        "Статистика модератора:\n"
        "Пользователей зарегистрировано сегодня: {registered_today}\n"
        "Пользователей зарегистрировано всего: {total_users}\n"
        "QR-кодов выдано сегодня: {qr_today}\n"
        "QR-кодов выдано всего: {total_qr}\n"
        "Активные QR-коды: {active_qr}\n"
        "Истекшие QR-коды: {expired_qr}"
    ),
    "stats_users": (
        "👥 <b>Статистика пользователей</b>\n\n"
        "Всего пользователей: <b>{total_users}</b>\n"
        "Новых пользователей сегодня: <b>{new_users_today}</b>\n"
        "Активных пользователей сегодня: <b>{active_users_today}</b>"
    ),
    "stats_users_admin": (
        "👥 Статистика пользователей\n"
        "Всего: {total_users} | Сегодня: {new_users_today}\n"
        "Сегодня зарегистрировались: {today_users}\n"
        "Запросили QR всего: {total_qr} | сегодня: {qr_today}"
    ),
    "stats_users_today_empty": "никого",
    "stats_donations": (
        "⭐ <b>Статистика донатов</b>\n\n"
        "Всего: <b>{total_count}</b> донатов на <b>{total_stars}</b> Stars\n"
        "Сегодня: <b>{today_count}</b> донатов на <b>{today_stars}</b> Stars\n\n"
        "{donors}"
    ),
    "stats_donors_empty": "Пожертвований пока нет.",
    "stats_donor_line": "{name}: {count} донат(ов), {stars} Stars",
    "stats_donors_all_title": "Все донаторы:",
    "stats_donors_today_title": "Сегодня:",
    "stats_expiring_empty": "Нет QR-кодов, истекающих в ближайшие 24 часа.",
    "stats_expiring_line": "• {name}: до {expires_at}",
    "stats_3xui_moderator": (
        "🌐 <b>Статистика 3X-UI</b>\n\n"
        "QR-кодов выдано всего: <b>{total_qr}</b>\n"
        "QR-кодов выдано сегодня: <b>{qr_today}</b>\n"
        "Истекают в ближайшие 24 часа: <b>{expiring_count}</b>\n"
        "{expiring}"
    ),
}
