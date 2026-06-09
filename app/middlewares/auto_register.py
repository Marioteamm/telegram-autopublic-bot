"""Auto-register users on private messages and callbacks."""
from __future__ import annotations

from aiogram import BaseMiddleware
from aiogram.enums import ChatType
from aiogram.types import CallbackQuery, Message

from app.container import get_profile_service


class AutoRegisterMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        bot = data.get("bot")
        if bot is None:
            return await handler(event, data)
        profile_service = get_profile_service()
        if isinstance(event, Message) and event.chat.type == ChatType.PRIVATE and event.from_user:
            profile_service.ensure_user_registered(event.from_user.id, bot)
        elif isinstance(event, CallbackQuery) and event.from_user:
            profile_service.ensure_user_registered(event.from_user.id, bot)
        return await handler(event, data)
