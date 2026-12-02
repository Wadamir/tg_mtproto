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
    "invalid_command": "Invalid command.",
    "invalid_language": "Invalid language.",
    "available_commands": (
        "Available commands:\n"
        "/register — get a VPN QR code\n"
        "/status — check how much VPN time remains"
    ),
    "command_register": "🔑 /register",
    "command_status": "⏳ /status",
    "command_help": "📖 Help",
    "command_qr": "🔲 QR",
    "vpn_help": (
        "How to connect:\n"
        "1. Download the Stresand app for your device.\n"
        "2. Press QR in this bot and open/capture the configuration image.\n"
        "3. Add the QR to Stresand using its scan/import function.\n"
        "4. Activate the added configuration and check the connection."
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
    "mode_buttons_title": "Available buttons:",
    "command_system": "🖥 /system",
    "command_users": "👥 /users",
    "command_stats": "📊 /stats",
    "vpn_status_none": "You have not issued any VPN configuration yet.",
    "vpn_status_expired": "Your VPN configuration issued at {issued_at} has expired.",
    "vpn_status": (
        "VPN configuration is active.\n"
        "Expires at: {expires_at}\n"
        "Remaining: {days} days, {hours} hours"
    ),
    "vpn_issued": (
        "VPN configuration issued\n\n"
        "Telegram ID: <code>{telegram_id}</code>\n"
        "Issued at: {issued_at}\n"
        "Inbound ID: {inbound_id}\n"
        "Client ID: <code>{client_id}</code>"
    ),
    "admin_access_denied": "Administrator access is required.",
    "admin_system": (
        "Server status:\n"
        "CPU: {cpu_percent}% ({cpu_count} cores)\n"
        "Load average: {load1} / {load5} / {load15}\n"
        "Uptime: {uptime}\n"
        "Memory: {memory_used} / {memory_total} MB ({memory_percent}%)\n"
        "Disk: {disk_used} / {disk_total} GB, free {disk_free} GB ({disk_percent}% used)"
    ),
    "admin_users_empty": "No registered users.",
    "admin_users_title": "Registered users: {count}",
    "admin_vpn_expired": "expired",
    "admin_vpn_remaining": "{days}d {hours}h remaining",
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
        "Bot statistics:\n"
        "Registered users: {total_users}\n"
        "Registered today: {registered_today}\n"
        "VPN registrations: {total_registrations}\n"
        "Users with active VPN: {active_users}\n"
        "Active VPN entries: {active_vpn}\n"
        "Total /start visits: {total_visits}\n"
        "Visits today: {visits_today}"
    ),
}