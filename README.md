# Telegram Bot MTProto & QR Generator

A production-ready Telegram bot based on Clean Architecture principles, designed to automatically spin up a native MTProto proxy server (`mtg` v2) via Docker Compose and provide users with instant connection links and scannable QR codes.

## 🧠 Architecture & Design

This project follows **Clean Architecture (light)** guidelines to maintain strict isolation of concerns, making it highly testable and extensible:

- **Thin Handlers (`bot/handlers/`)**: Purely deal with the Telegram API layer, parsing incoming commands (`/proxy`), and passing execution to services.
- **Decoupled Business Logic (`bot/services/`)**: The core application rules (link calculation, canvas painting, and QR formatting) are standard Python classes independent of `aiogram`.
- **Explicit Dependency Injection (`bot/setup.py`)**: Acts as the **Composition Root**. All services and configuration layers are initialized once at startup and cleanly wired into the Dispatcher's workflow data.
- **Fail-Fast Configuration (`bot/config/settings.py`)**: Environment variables are strictly parsed and validated using **Pydantic** on startup.

---

## 📁 Project Structure

```text
├── bot/
│   ├── main.py              # Application entry point
│   ├── setup.py             # Composition root (dependency wiring factory)
│   ├── config/              # Centralized Pydantic settings loading
│   ├── handlers/            # Thin routers (commands, messages, callbacks)
│   ├── keyboards/           # Interactive UI layers (inline/reply)
│   ├── services/            # Pure business logic models (ProxyService, QR)
│   ├── repositories/        # Data access abstractions
│   └── db/                  # Infrastructure database engines (SQLite)
├── storage/                 # Local directory for persistent SQLite data
├── .env.example             # Template for secure environment variables
├── Dockerfile               # Multi-stage optimized application container
├── docker-compose.yml       # Production deployment multi-container stack
└── docker-compose.dev.yml   # Sandbox local mount development setup
```

---

## ⚙️ Configuration Setup

1. Copy the template variable configuration file to production state:

    ```bash
    cp .env.example .env
    ```

2. Open `.env` and fill out your environment-specific credentials:

    ```ini
    # Telegram Bot Configuration
    BOT_TOKEN=1234567890:ABCdefGhIJKlmNoPQRsTUVwxyZ
    BOT_ADMIN_ID=123456789

    # Application Environment
    APP_ENV=production
    APP_DEBUG=false

    # Database Storage Path
    DB_PATH=storage/db/bot.sqlite3

    # MTProto Proxy Infrastructure Configuration
    MTPROTO_PORT=443
    SERVER_PUBLIC_IP=185.xxx.xx.xx   # Your Beget VPS External Dedicated IP
    MTPROTO_SECRET=ee11111111111111111111111111111111google.com
    ```

    _Note: Ensure your `MTPROTO_SECRET` represents a valid 32-character hex string starting with `ee` coupled with a valid domain for proper Fake TLS emulation._

---

### 🔑 How to Generate a Valid MTProto Fake TLS Secret

To generate a mathematically valid `MTPROTO_SECRET` that emulates TLS traffic to a popular domain (e.g., `google.com`), run the following single command on your server or local machine:

```bash
docker run --rm nineseconds/mtg:2 generate-secret --hex google.com
```

**What this does:**

1. Spins up a temporary lightweight `mtg` tool container.
2. Generates a secure, cryptographically sound 32-character hexadecimal string prefixed with `ee`.
3. appends the hex-encoded domain representation of `google.com` to the end.
4. Outputs the complete string to your terminal and removes the temporary container.

**Example Output:**

```text
ee11111111111111111111111111111111676f6f676c652e636f6d
```

Simply copy this entire output string from your console and paste it into the `MTPROTO_SECRET=` field inside your `.env` file.

## 🚀 Deployment & Operations

The entire stack (the Go-based MTProto proxy node and the python bot wrapper) is provisioned automatically with a single command via Docker orchestration.

### Production Environment Run

To build images and spin up isolated background daemons on your Beget server:

```bash
docker-compose up --build -d
```

### Local Development Loop

To spin up a live sandbox tracking system changes via active workspace path volume mounts:

```bash
docker-compose -f docker-compose.dev.yml up --build
```

---

## 🛠 Features Verification

- `/start` — Initializes onboarding interface.
- `/proxy` — Dynamically queries `ProxyService`, evaluates active container host mappings, constructs native `tg://proxy` invitation endpoints, and returns a binary standard stream-painted raw uncompressed PNG QR code.

---

## 📄 License

Distributed under the MIT License.
