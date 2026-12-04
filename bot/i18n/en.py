LANGUAGE_CODE = "en"
LANGUAGE_NAME = "English"
LANGUAGE_FLAG = "🇬🇧"

MESSAGES = {
    "language_flag": LANGUAGE_FLAG,
    "language_name": LANGUAGE_NAME,
    "language_prompt": "Hello! Choose your language:\n\nПривет! Выберите язык:",
    "language_ru": "Russian",
    "language_en": "English",
    "hello": "👋 Hello, {name}! Selected language: {selected_language}.",
    "welcome_back": "👋 Welcome back, {name}!",
    "not_specified": "Not specified",
    "choose_language_first": "Choose a language with /start first.",
    "vpn_register_error": "Could not register VPN. Please try again later.",
    "invalid_command": "I didn't understand. Please send a correct command or press /start.",
    "invalid_language": "Invalid language.",
    "command_help": "📖 Help",
    "command_vpn": "🔐 VPN",
    "command_language": "🌐 Language",
    "command_donate": "⭐ Donate",
    "command_admin_message": "✉️ Message admin",
    "donate_title": "Support the project",
    "donate_description": "Choose a donation amount.",
    "donate_10_stars": "⭐ 10",
    "donate_100_stars": "⭐ 100",
    "donate_500_stars": "⭐ 500",
    "donate_1000_stars": "⭐ 1000",
    "admin_message_prompt": "Send your message for the administrator.",
    "admin_message_cancel_hint": "Send /start to cancel.",
    "admin_message_saved": "Your message has been saved and sent to the administrator.",
    "admin_message_invalid": "Message must contain 1 to 4000 characters.",
    "admin_message_notification": (
        "New support message\n"
        "From: {name} (ID: <code>{telegram_id}</code>)\n"
        "Username: {username}\n"
        "Time: {created_at}\n\n"
        "{message}"
    ),
    "donation_saved": "Thank you for your {stars} Stars donation! We work for you!",
    "vpn_help": (
        "How to connect VPN:\n\n"
        "Streisand is recommended for the easiest setup, but you can use any compatible VPN application.\n\n"
        "1. Install an app (Streisand is recommended):\n"
        "   Apple iPhone/iPad: https://apps.apple.com/us/app/streisand/id6450534064\n"
        "   Android: https://play.google.com/store/apps/details?id=app.streisand.vpn\n\n"
        "2. In the bot, press <b>VPN</b>.\n"
        "   The bot creates a personal configuration and sends its QR code.\n\n"
        "3. Open Streisand and allow camera access.\n"
        "   Choose <b>Scan QR code</b>, <b>Add configuration</b>, or the <b>+</b> button.\n"
        "   Point the camera at the QR image in Telegram, or save the image and select it with <b>Import QR</b>.\n\n"
        "4. If a list of configurations is shown, select the new profile.\n"
        "   Give it a recognizable name only if Streisand asks for it.\n\n"
        "5. Press <b>Connect</b> / <b>Start</b>.\n"
        "   Grant VPN permission to your device on the first connection.\n\n"
        "6. Keep the app running in the background and verify that the VPN status is connected.\n"
        "   If the profile does not connect, try another network or disable airplane mode, then reconnect."
    ),
    "admin_available_commands": (
        "Administrator/moderator commands:\n"
        "/system — server load\n"
        "/users — registered users\n"
        "/stats — bot statistics"
    ),
    "role_user": "👤 User",
    "role_moderator": "🛡 Moderator",
    "role_admin": "👑 Admin",
    "role_changed": "Mode switched to: {role}",
    "role_switch_title": "🔄 Switch mode:",
    "moderator_stats_button": "📊 Statistics",
    "stats_users_button": "👥 Users",
    "stats_donations_button": "⭐ Donations",
    "stats_3xui_button": "🌐 3X-UI",
    "mode_buttons_title": "Available buttons:",
    "command_system": "🖥 /system",
    "command_users": "👥 /users",
    "command_stats": "📊 /stats",
    "vpn_status_none": "You have not issued any VPN configuration yet.",
    "vpn_status_expired": "Your VPN configuration issued at {issued_at} has expired.",
    "vpn_qr_expired": "Sorry, your QR code has expired.",
    "vpn_status": (
        "VPN configuration is active.\n"
        "Expires at: {expires_at}\n"
        "Remaining: {days} days, {hours} hours, {minutes} minutes"
    ),
    "vpn_status_long": (
        "VPN configuration is active.\n"
        "Expiry period: more than one year."
    ),
    "vpn_usage_short": "Open a compatible VPN app (Streisand is recommended), import this QR code or configuration, select the new profile, and press Connect.\n\nFor more information about using VPN, read the “Help” section: /help",
    "vpn_help_link": "/help",
    "vpn_issued": (
        "VPN configuration issued\n\n"
        "Issued at: {issued_at}\n"
        "Valid for: {duration_days} days\n"
        "Expires at: {expires_at}"
    ),
    "vpn_request_extension": "Request extension",
    "vpn_extension_sent": "Extension request was sent: {requested_at}",
    "vpn_extension_requested": "Extension request sent.",
    "vpn_extension_notification": (
        "QR code extension request\n"
        "User: {name} (ID: <code>{telegram_id}</code>)\n"
        "Username: {username}\n"
        "QR code remaining: {remaining}\n"
        "Request sent: {requested_at}"
    ),
    "vpn_extension_extended": "QR code extended by {hours} hours. New expiry: {expires_at}",
    "vpn_extension_approved": "Extension for {hours} hours has been approved.\nNew expiry time: {expires_at}\nRemaining: {remaining}",
    "vpn_extension_admin_approved": "Extension approved for {name} (TG: <code>{telegram_id}</code>)\nDuration: {hours} hours\nNew expiry: {expires_at}",
    "vpn_extension_declined": "Your QR code extension was declined by an administrator.",
    "vpn_extension_declined_wait": "You can request another extension in {remaining}.",
    "vpn_extension_failed": "Could not extend the QR code. Please try again later.",
    "support_rate_limited": "Messages can be sent no more than once per hour. Try again in {remaining}.",
    "vpn_recreate_prompt": "Your QR code may have been deleted. Would you like to get a new one?",
    "vpn_recreate_yes": "Yes",
    "vpn_recreate_no": "No",
    "vpn_recreate_declined": "You can always try to get a new QR code again.",
    "admin_access_denied": "Administrator access is required.",
    "admin_system": (
        "Server status:\n"
        "CPU: {cpu_percent}% ({cpu_count} cores)\n"
        "{load_indicator} CPU load: 1 min — {cpu_1_min}% | 1 hour — {cpu_1_hour}% | 24 hours — {cpu_24_hours}%\n"
        "Uptime: {uptime}\n"
        "Memory: {memory_used} / {memory_total} MB ({memory_percent}%)\n"
        "Disk: {disk_used} / {disk_total} GB, free {disk_free} GB ({disk_percent}% used)"
    ),
    "admin_system_compact": (
        "⚙️ <b>System Information</b>\n\n"
        "Uptime: {uptime}\n"
        "CPU Usage: {cpu_percent}%\n"
        "Memory Usage: {memory_percent}% (Bot RSS: {bot_rss_mb} MB)\n"
        "Disk Space: {disk_percent}% used ({disk_path})"
    ),
    "admin_users_empty": "No registered users.",
    "admin_users_title": "Registered users: {count}",
    "admin_extension_requests": "Extension requests",
    "admin_extension_requests_empty": "There are no pending extension requests.",
    "admin_vpn_expired": "expired",
    "admin_vpn_remaining": "{days}d {hours}h {minutes}m remaining",
    "admin_user_row": (
        "ID: <code>{telegram_id}</code>\n"
        "Name: {name}\n"
        "Registered: {registered_at}\n"
        "Language: {language}\n"
        "VPN issued: {issued_at}\n"
        "VPN expires: {expires_at}\n"
        "Status: {status}"
    ),
    "admin_stats": (
        "📊 Bot Statistics\n"
        "Users total: {total_users} / today: {registered_today}\n"
        "VPN issued total: {total_registrations} / today: {registrations_today}\n"
        "Active VPN: {active_vpn}"
    ),
    "admin_3xui_stats": (
        "🌐 3X-UI Statistics\n"
        "Inbound: {inbound_total} total, IDs: {inbound_ids}\n"
        "\n"
        "👤 3X-UI Clients\n"
        "{clients}\n"
        "Inactive clients: {inactive_clients}\n"
        "\n"
        "{groups}"
    ),
    "3xui_expired": "expired",
    "3xui_not_tg_client": "Not tg client",
    "3xui_remaining": "{days}d {hours}h remaining",
    "3xui_clients_empty": "No clients.",
    "3xui_active_clients_empty": "No active clients.",
    "3xui_groups_empty": "No groups.",
    "3xui_clients_truncated": "… showing 30 of {total}",
    "admin_3xui_stats_unavailable": "3X-UI statistics are temporarily unavailable.",
    "moderator_stats": (
        "Moderator statistics:\n"
        "Registered users today: {registered_today}\n"
        "Registered users total: {total_users}\n"
        "QR codes issued today: {qr_today}\n"
        "QR codes issued total: {total_qr}\n"
        "Active QR codes: {active_qr}\n"
        "Expired QR codes: {expired_qr}"
    ),
    "stats_users": (
        "👥 <b>Users Statistics</b>\n\n"
        "Total users: <b>{total_users}</b>\n"
        "New users today: <b>{new_users_today}</b>\n"
        "Active users today: <b>{active_users_today}</b>"
    ),
    "stats_users_admin": (
        "👥 User Statistics\n"
        "Total: {total_users} | Today: {new_users_today}\n"
        "Registered today: {today_users}\n"
        "QR requests total: {total_qr} | today: {qr_today}"
    ),
    "stats_users_today_empty": "nobody",
    "stats_donations": (
        "⭐ <b>Donation Statistics</b>\n\n"
        "Total: <b>{total_count}</b> donations, <b>{total_stars}</b> Stars\n"
        "Today: <b>{today_count}</b> donations, <b>{today_stars}</b> Stars\n\n"
        "{donors}"
    ),
    "stats_donors_empty": "No donations yet.",
    "stats_donor_line": "{name}: {count} donation(s), {stars} Stars",
    "stats_donors_all_title": "All donors:",
    "stats_donors_today_title": "Today:",
    "stats_expiring_empty": "No QR codes expire in the next 24 hours.",
    "stats_expiring_line": "• {name}: until {expires_at}",
    "stats_3xui_moderator": (
        "🌐 <b>3X-UI Statistics</b>\n\n"
        "QR codes issued total: <b>{total_qr}</b>\n"
        "QR codes issued today: <b>{qr_today}</b>\n"
        "Expiring in the next 24 hours: <b>{expiring_count}</b>\n"
        "{expiring}"
    ),
}