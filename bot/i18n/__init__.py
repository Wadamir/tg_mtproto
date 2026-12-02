import importlib
import pkgutil
from types import ModuleType


def _load_translations() -> dict[str, dict]:
    translations: dict[str, dict] = {}
    package = __name__

    for module_info in pkgutil.iter_modules(__path__):
        if module_info.name.startswith("_"):
            continue
        module: ModuleType = importlib.import_module(f"{package}.{module_info.name}")
        messages = getattr(module, "MESSAGES", None)
        if not isinstance(messages, dict):
            continue

        language_code = getattr(module, "LANGUAGE_CODE", module_info.name)
        translations[language_code] = messages

    if "en" not in translations:
        raise RuntimeError("Default i18n module 'en' is missing")
    return translations


TRANSLATIONS = _load_translations()


def language_codes() -> tuple[str, ...]:
    return tuple(TRANSLATIONS)


def language_name(language: str) -> str:
    messages = TRANSLATIONS.get(language)
    if not messages:
        return language
    return messages.get("language_name", language)


def language_flag(language: str) -> str:
    messages = TRANSLATIONS.get(language)
    if not messages:
        return ""
    return messages.get("language_flag", "")


def text(language: str | None, key: str, **values) -> str:
    messages = TRANSLATIONS.get(language or "en", TRANSLATIONS["en"])
    template = messages.get(key)
    if template is None:
        template = TRANSLATIONS["en"][key]
    return template.format(**values)
