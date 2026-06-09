# Telegram Channel Autopublic Bot

Multi-tenant Telegram bot for **automatic responses in channel discussion groups** and **footer append in channel posts**. Built with [aiogram 3](https://docs.aiogram.dev/).

Each user who opens the bot gets an isolated profile (channel ID, discussion group ID, text, media, button, footer links). The main bot can also host up to **2 child bots per user** — separate BotFather tokens with their own settings, running on the same server process.

## Architecture

```
app/
├── main.py                 # Entry point
├── config.py               # Environment, constants, defaults
├── container.py            # Dependency injection (services)
├── states.py               # FSM state groups
│
├── handlers/               # Telegram update handlers (thin layer)
│   ├── start.py
│   ├── profile.py
│   ├── profile_views.py
│   ├── channels.py
│   ├── child_bots.py
│   └── settings.py
│
├── services/               # Business logic (no Telegram UI)
│   ├── profile_service.py
│   ├── discussion_service.py
│   ├── footer_service.py
│   ├── child_bot_service.py
│   └── validation_service.py
│
├── storage/                # Persistence (Repository pattern)
│   ├── models.py           # dataclasses
│   ├── repository.py       # abstract contract
│   ├── json_repository.py  # current backend (config.json)
│   ├── sqlite_repository.py# stub for future migration
│   ├── migrations.py
│   ├── database.py         # factory
│   └── sql/schema.sql
│
├── middlewares/
│   └── auto_register.py
│
├── ui/                     # Keyboards & message templates
│   ├── keyboards.py
│   ├── texts.py
│   └── menu.py
│
└── utils/
    ├── helpers.py
    └── logger.py
```

**Layers:** `handlers` → `services` → `storage`. UI (keyboards, texts) is separated from business logic.

## What it does

When a channel publishes a new post:

| Mode | Behavior |
|------|----------|
| **Discussion only** | Bot replies in the linked discussion group with text/GIF + inline button |
| **Channel only** | Bot appends a footer (paragraph + HTML links) to the channel post |
| **Both** | Both actions above |

Users configure everything via inline menu or slash commands in a private chat with the bot.

### Child bots

From the main bot, a user can submit a BotFather token. The server starts long polling for that bot and routes updates through the same handler logic. Limit: **2 child bots per Telegram account**.

## Requirements

- Python 3.10+
- Telegram bot token from [@BotFather](https://t.me/BotFather)

## Installation

```bash
git clone <repository-url>
cd bot-autopublic
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Edit .env — set BOT_TOKEN
```

## Run

```bash
python -m app.main
# or backward-compatible:
python bot.py
```

## Configuration

| Variable | Description |
|----------|-------------|
| `BOT_TOKEN` | Main bot token (required) |
| `SUPER_ADMIN_IDS` | Comma-separated Telegram user IDs of server owners (see [SECURITY.md](SECURITY.md)) |
| `STORAGE_BACKEND` | `json` (default) or `sqlite` (stub) |
| `SQLITE_PATH` | Path to SQLite file when backend is sqlite |

Data is stored in `config.json` by default (gitignored). Copy `config.example.json` for a fresh install.

### Access model

- **Registered users** (`registered_users`) — anyone who opens the bot; can configure their own profile via menu/commands.
- **Super-admins** (`admins`) — IDs from `SUPER_ADMIN_IDS` only; not auto-assigned on `/start`.
- Legacy configs where all users were in `admins` are migrated on first load.

Each user edits **only their profile**; channel/group IDs cannot be shared between users in the same bot scope.

### Bot permissions

**In channel:** admin with **Edit messages**.

**In discussion group:** admin with **Send messages**.

Forward any channel post to the bot to auto-detect channel ID.

## Commands

| Command | Description |
|---------|-------------|
| `/start`, `/menu` | Control panel |
| `/status` | Current settings |
| `/preview` | Preview reply and footer |
| `/send` | Test message to discussion group |
| `/pause`, `/resume` | Pause or resume automation |
| `/set_text`, `/set_gif`, `/set_button`, `/set_url` | Edit reply content |
| `/set_mode` | Post mode: discussion / channel / both |
| `/set_channel_id`, `/set_group_id` | Bind IDs |
| `/set_channel_footer`, `/set_channel_links` | Channel footer |
| `/cancel` | Cancel FSM step |

## Storage migration (JSON → SQLite)

1. Schema: `app/storage/sql/schema.sql`
2. Implement `SqliteStorageRepository` (stub in `sqlite_repository.py`)
3. Set `STORAGE_BACKEND=sqlite`

Services use the `StorageRepository` interface — no handler changes required.

## Tests

```bash
pip install -r requirements.txt
pytest
```

## Security

See [SECURITY.md](SECURITY.md) for the access model, secrets handling, and env variables.

- Never commit `.env` or `config.json`
- Rotate tokens exposed in old commits
- `config.json` contains child bot tokens — treat as secrets

## License

MIT — see [LICENSE](LICENSE).

## Author

DEV: [DeepLish](https://t.me/DeepLish)
