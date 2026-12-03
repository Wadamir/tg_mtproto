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
- `/status` shows the remaining VPN registration period.
- For `BOT_ADMIN_ID`, `/system`, `/users`, and `/stats` provide server,
  registered-user, and bot statistics.
- `BOT_MODERATOR_IDS` is an optional comma-separated list of Telegram IDs
  with the same admin-command permissions. Separate IDs with commas, semicolons,
  or spaces, for example: `BOT_MODERATOR_IDS=123456789,987654321`.
- `VPN_DURATION_DAYS` controls the number of days assigned to each new VPN
  registration. It must be an integer greater than zero.

- `DONATION_1`, `DONATION_2`, `DONATION_3`, and `DONATION_4` set the four
  supported Telegram Stars donation amounts. Defaults are `10`, `100`, `500`,
  and `1000`.
- `XUI_EXPAND_1`, `XUI_EXPAND_2`, `XUI_EXPAND_3`, and `XUI_EXPAND_4` set the
  four VPN extension options in hours. Defaults are `1`, `24`, `168`, and `720`.

## 3X-UI configuration

Set these values in `.env`:

```ini
XUI_ACCESS_URL=replace_with_xui_access_url
XUI_API_TOKEN=replace_with_xui_api_token
VPN_DURATION_DAYS=7
DONATION_1=10
DONATION_2=100
DONATION_3=500
DONATION_4=1000
XUI_EXPAND_1=1
XUI_EXPAND_2=24
XUI_EXPAND_3=168
XUI_EXPAND_4=720
XUI_INBOUND_ID=replace_with_inbound_id
XUI_FREE_GROUP=tg_free
XUI_PAID_GROUP=tg_paid
XUI_VIP_GROUP=
XUI_VERIFY_SSL=false
XUI_LIMIT_HWID=1
```

Paste the complete `Access URL` displayed in 3X-UI, for example:

```ini
XUI_ACCESS_URL=https://panel.example.com:8443/your-panel-path/
```

The bot reads the scheme and port from this URL, then connects locally through
`127.0.0.1`. Docker uses host networking, so the container can reach the panel.

`XUI_INBOUND_ID` is optional when exactly one inbound is enabled. Set it to
the numeric ID shown by 3X-UI if there are several enabled inbounds.

`XUI_FREE_GROUP` assigns newly issued free VPN clients to the 3X-UI client
group with this name. If omitted or left empty, newly issued free clients are
created without a client-group assignment.
`XUI_PAID_GROUP` and `XUI_VIP_GROUP` are reserved for later paid/VIP
membership rules.

At startup, the bot checks every non-empty client-group variable against the
3X-UI client groups API. The bot stops with a configuration error if a named
group does not exist. Leave a variable empty to skip both the check and the
corresponding future assignment.

Generate `XUI_API_TOKEN` in 3X-UI under **Settings → Security → API Token**
with the `admin` scope, copy it once, and keep it in `.env`.

The VPN server address is detected automatically. It may come from inbound
WebSocket/Reality/TLS settings or from the server network route; no public IP
environment variable is required.

### Installing 3X-UI

Install 3X-UI on the same server from the official installation script:

```bash
bash <(curl -Ls https://raw.githubusercontent.com/MHSanaei/3x-ui/master/install.sh)
```

During installation, record:

1. The complete `Access URL` shown in the panel settings.
2. The admin username and password.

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
