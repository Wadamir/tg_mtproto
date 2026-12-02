from bot.i18n import en, ru


TRANSLATIONS = {
    "en": en.MESSAGES,
    "ru": ru.MESSAGES,
}


def text(language: str | None, key: str, **values) -> str:
    messages = TRANSLATIONS.get(language or "en", TRANSLATIONS["en"])
    template = messages.get(key)
    if template is None:
        template = TRANSLATIONS["en"][key]
    return template.format(**values)
