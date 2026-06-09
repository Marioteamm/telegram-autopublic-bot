"""Generic helpers without Telegram or storage dependencies."""
from __future__ import annotations

from typing import Optional

from aiogram import Bot
from aiogram.types import Message, MessageOriginChannel

from app.config import MAIN_BOT_TOKEN


def as_int_id(value: object | None) -> Optional[int]:
    if value is None:
        return None
    try:
        return int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 1)] + "…"


def token_key(token: str) -> str:
    return (token or "").strip()


def child_scope_key_for_token(token: str) -> str:
    prefix = token.strip().split(":", 1)[0]
    return f"child:{prefix}"


def is_main_bot_instance(bot: Bot) -> bool:
    return (getattr(bot, "token", None) or "").strip() == MAIN_BOT_TOKEN


def scope_key(bot: Bot) -> str:
    if is_main_bot_instance(bot):
        return "main"
    return f"child:{bot.token.split(':', 1)[0]}"


def channel_id_from_forward(message: Message) -> Optional[int]:
    if message.forward_from_chat and message.forward_from_chat.id is not None:
        return message.forward_from_chat.id
    origin = message.forward_origin
    if isinstance(origin, MessageOriginChannel) and origin.chat and origin.chat.id is not None:
        return origin.chat.id
    return None


def parse_id_from_command(text: str | None) -> Optional[int]:
    parts = (text or "").split(maxsplit=1)
    if len(parts) < 2:
        return None
    try:
        return int(parts[1].strip())
    except ValueError:
        return None
