from datetime import datetime, timezone

from bot.i18n import text


def parse_utc(value: str) -> datetime | None:
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S UTC").replace(
            tzinfo=timezone.utc
        )
    except (TypeError, ValueError):
        return None


def format_remaining_text(language: str, seconds: float) -> str:
    seconds = max(int(seconds), 0)
    hours, remainder = divmod(seconds, 3600)
    minutes = remainder // 60
    if hours:
        return text(
            language,
            "remaining_with_hours",
            hours=hours,
            minutes=minutes,
        )
    return text(language, "remaining_minutes", minutes=minutes)
