"""Application configuration and defaults."""
from __future__ import annotations

import os
import re

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

# Токен: BotFather (обов'язково через змінну середовища BOT_TOKEN).
# CHANNEL_ID / GROUP_CHAT_ID / ADMIN_ID — лише для міграції старого плоского config.json.
BOT_TOKEN = (os.environ.get("BOT_TOKEN") or "").strip()
if not BOT_TOKEN:
    raise RuntimeError(
        "BOT_TOKEN не задано. Створіть .env (див. .env.example) або export BOT_TOKEN=..."
    )
MAIN_BOT_TOKEN = BOT_TOKEN
CHANNEL_ID = -1002332519751
GROUP_CHAT_ID = -1002699304769
ADMIN_ID = 6774041533


def _parse_super_admin_ids() -> frozenset[str]:
    raw = (
        os.environ.get("SUPER_ADMIN_IDS")
        or os.environ.get("SUPER_ADMIN_ID")
        or str(ADMIN_ID)
    )
    return frozenset(part.strip() for part in raw.split(",") if part.strip())


SUPER_ADMIN_IDS = _parse_super_admin_ids()

CONFIG_FILE = "config.json"

DEV_CREDIT_HTML = (
    '\n\n<i>DEV: <a href="https://t.me/DeepLish">DeepLish</a> | '
    '<a href="https://t.me/DeepLish">https://t.me/DeepLish</a></i>'
)

BOTFATHER_TOKEN_RE = re.compile(r"^\d{5,}:[A-Za-z0-9_-]{30,}$")

MAX_CHILD_BOTS_PER_USER = 2
CHILD_BOTS_SYNC_INTERVAL_SEC = 5 * 3600

DEFAULT_PROFILE = {
    "channel_id": None,
    "group_chat_id": None,
    "text": "Новий пост! Не пропустіть!",
    "gif_url": "",
    "button_text": "Перейти",
    "button_url": "https://t.me/your_channel",
    "post_mode": "both",
    "channel_footer_text": "",
    "inline_links": [],
    "paused": False,
}

PROFILE_KEYS = frozenset(DEFAULT_PROFILE.keys())
