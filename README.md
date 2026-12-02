# Telegram Onboarding Bot

Минимальный Telegram-бот для регистрации пользователя.

## Поведение

- `/start` показывает приветствие и предлагает выбрать язык:
  - Русский
  - English
- После выбора сохраняет в SQLite:
  - Telegram ID
  - имя
  - фамилию
  - дату регистрации
  - выбранный язык
- Бот отправляет сохранённые данные сообщением.

## Запуск

```bash
cp .env.example .env
# Укажите BOT_TOKEN и DB_PATH в .env
docker compose -f docker-compose.dev.yml up --build
```

База данных по умолчанию хранится в `storage/db/bot.sqlite3`.
