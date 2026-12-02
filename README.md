# Telegram Onboarding Bot

A minimal Telegram bot for user registration.

## Behavior

- `/start` displays a greeting and offers a language choice:
  - Russian
  - English
- After selection, the bot saves the following information in SQLite:
  - Telegram ID
  - First name
  - Last name
  - Registration date
  - Selected language
- The bot sends the saved data back in a message.

## Running

```bash
cp .env.example .env
# Set BOT_TOKEN and DB_PATH in .env
docker compose -f docker-compose.dev.yml up --build
```

By default, the database is stored in `storage/db/bot.sqlite3`.
