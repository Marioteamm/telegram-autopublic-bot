"""Channel post footer append logic."""
from __future__ import annotations

import html
from typing import Any

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import Message, ReplyParameters

from app.utils.helpers import truncate
from app.utils.logger import get_logger

logger = get_logger(__name__)

MAX_CHANNEL_TEXT = 4096
MAX_CHANNEL_CAPTION = 1024


class FooterService:
    @staticmethod
    def build_footer_html(config: dict[str, Any]) -> str:
        chunks: list[str] = []
        footer_text = (config.get("channel_footer_text") or "").strip()
        if footer_text:
            chunks.append(html.escape(footer_text))
        link_bits: list[str] = []
        for item in config.get("inline_links") or []:
            if not isinstance(item, dict):
                continue
            label = (item.get("label") or "").strip()
            url = (item.get("url") or "").strip()
            if not url or not label:
                continue
            if not url.startswith(("http://", "https://", "tg://")):
                continue
            safe_url = html.escape(url, quote=True)
            link_bits.append(f'<a href="{safe_url}">{html.escape(label)}</a>')
        if link_bits:
            chunks.append(", ".join(link_bits))
        return "\n\n".join(chunks) if chunks else ""

    async def append_to_channel_post(self, message: Message, config: dict[str, Any]) -> None:
        channel_id = config.get("channel_id")
        if not channel_id:
            return
        bot = message.bot
        footer = self.build_footer_html(config)
        if not footer:
            logger.warning("Режим channel: порожній футер")
            return

        if message.text is not None:
            combined = truncate(html.escape(message.text) + "\n\n" + footer, MAX_CHANNEL_TEXT)
            try:
                await bot.edit_message_text(
                    chat_id=message.chat.id,
                    message_id=message.message_id,
                    text=combined,
                    parse_mode="HTML",
                    disable_web_page_preview=True,
                )
                logger.info("Дописано футер у текст поста каналу (message_id=%s)", message.message_id)
                return
            except TelegramBadRequest as exc:
                logger.warning("Не вдалося змінити текст поста: %s", exc)
            try:
                await self._send_footer_reply(message, channel_id, footer, bot)
            except TelegramBadRequest as exc:
                logger.error("Не вдалося надіслати футер: %s", exc)
            return

        if (
            message.photo
            or message.video
            or message.animation
            or message.document
            or message.audio
            or message.voice
            or message.video_note
        ):
            cap = message.caption or ""
            combined_cap = truncate(
                (html.escape(cap) + "\n\n" + footer) if cap else footer,
                MAX_CHANNEL_CAPTION,
            )
            try:
                await bot.edit_message_caption(
                    chat_id=message.chat.id,
                    message_id=message.message_id,
                    caption=combined_cap,
                    parse_mode="HTML",
                )
                logger.info("Дописано футер у підпис поста каналу (message_id=%s)", message.message_id)
                return
            except TelegramBadRequest as exc:
                logger.warning("Не вдалося змінити підпис: %s", exc)
            try:
                await self._send_footer_reply(message, channel_id, footer, bot)
            except TelegramBadRequest as exc:
                logger.error("Не вдалося надіслати футер: %s", exc)
            return

        logger.info("Тип поста не підтримується для допису: %s", message.content_type)

    @staticmethod
    async def _send_footer_reply(
        message: Message, channel_id: int, footer: str, bot: Bot
    ) -> None:
        await bot.send_message(
            chat_id=channel_id,
            text=footer,
            parse_mode="HTML",
            reply_parameters=ReplyParameters(message_id=message.message_id),
            disable_web_page_preview=True,
        )
        logger.info("Надіслано футер відповіддю до поста (message_id=%s)", message.message_id)
