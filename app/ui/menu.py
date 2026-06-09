"""Telegram UI helpers."""
from __future__ import annotations

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message


async def edit_or_send_menu(
    query: CallbackQuery, text: str, keyboard: InlineKeyboardMarkup
) -> None:
    if query.message and isinstance(query.message, Message):
        try:
            await query.message.edit_text(text, parse_mode="HTML", reply_markup=keyboard)
            return
        except TelegramBadRequest:
            try:
                await query.message.edit_caption(
                    caption=text, parse_mode="HTML", reply_markup=keyboard
                )
                return
            except TelegramBadRequest:
                pass
    if query.from_user:
        await query.bot.send_message(
            query.from_user.id, text, parse_mode="HTML", reply_markup=keyboard
        )
