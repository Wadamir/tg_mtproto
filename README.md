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
- `/register` creates a VPN client in 3X-UI, returns a QR code, and saves the
  issuance time and QR details in SQLite.

## 3X-UI configuration

Set these values in `.env`:

```ini
XUI_PANEL_HOST=replace_with_panel_host
XUI_PANEL_PORT=replace_with_panel_port
XUI_WEB_BASE_PATH=replace_with_web_base_path
XUI_USERNAME=replace_with_xui_username
XUI_PWD=replace_with_xui_password
XUI_INBOUND_ID=replace_with_inbound_id
XUI_VERIFY_SSL=false
```

The bot connects to 3X-UI only through loopback. Docker uses host networking,
so the container can reach the local panel.

`XUI_INBOUND_ID` is optional when exactly one inbound is enabled. Set it to
the numeric ID shown by 3X-UI if there are several enabled inbounds.

`XUI_PANEL_PORT` and `XUI_WEB_BASE_PATH` must match the panel installation:

- `XUI_PANEL_PORT` is the TCP port configured for the 3X-UI web interface.
- `XUI_WEB_BASE_PATH` is the value of **Settings → General → Web Base Path**
  without a leading or trailing slash.
- `XUI_USERNAME` and `XUI_PWD` are the credentials of a 3X-UI administrator.

The VPN server address is detected automatically. It may come from inbound
WebSocket/Reality/TLS settings or from the server network route; no public IP
environment variable is required.

### Installing 3X-UI

Install 3X-UI on the same server from the official installation script:

```bash
bash <(curl -Ls https://raw.githubusercontent.com/MHSanaei/3x-ui/master/install.sh)
```

During installation, record:

1. The panel port printed in the terminal.
2. The admin username and password.
3. The Web Base Path configured in the panel.

Verify the local listening address and port:

```bash
ss -ltnp | grep 8443
```

Replace `8443` with the actual panel port. The panel must accept connections
from `127.0.0.1`; external panel access is not required by the bot.

## Running

```bash
cp .env.example .env
# Set BOT_TOKEN and DB_PATH in .env
docker compose -f docker-compose.dev.yml up --build
```

By default, the database is stored in `storage/db/bot.sqlite3`.
