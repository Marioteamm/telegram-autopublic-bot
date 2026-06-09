"""Discussion group auto-reply logic."""
from __future__ import annotations

from typing import Any

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

from app.utils.logger import get_logger

logger = get_logger(__name__)


class DiscussionService:
    @staticmethod
    def build_keyboard(config: dict[str, Any]) -> InlineKeyboardMarkup:
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text=config["button_text"], url=config["button_url"])]
            ]
        )

    async def reply_to_channel_post(self, message: Message, config: dict[str, Any]) -> None:
        keyboard = self.build_keyboard(config)
        text = config["text"]
        try:
            if config.get("gif_url"):
                await message.reply_animation(
                    animation=config["gif_url"],
                    caption=text,
                    reply_markup=keyboard,
                )
            else:
                await message.reply(text=text, reply_markup=keyboard)
            logger.info("Відповідь у чаті обговорень (message_id=%s)", message.message_id)
        except Exception as exc:
            logger.error("Помилка відповіді: %s", exc)
            raise

    async def send_test(self, bot, group_id: int, config: dict[str, Any]) -> None:
        keyboard = self.build_keyboard(config)
        body = config["text"]
        if config.get("gif_url"):
            await bot.send_animation(
                chat_id=group_id,
                animation=config["gif_url"],
                caption=body,
                reply_markup=keyboard,
            )
        else:
            await bot.send_message(chat_id=group_id, text=body, reply_markup=keyboard)
