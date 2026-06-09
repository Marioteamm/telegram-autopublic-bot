"""Profile commands: status, preview, send."""
from __future__ import annotations

from aiogram import Router, types
from aiogram.filters import Command

from app.handlers.profile_views import answer_preview, answer_send_test, answer_status

router = Router(name="profile")


@router.message(Command("send"))
async def cmd_send(message: types.Message) -> None:
    if not message.from_user:
        return
    await answer_send_test(message, message.from_user.id)


@router.message(Command("status"))
async def cmd_status(message: types.Message) -> None:
    if not message.from_user:
        return
    await answer_status(message, message.from_user.id)


@router.message(Command("preview"))
async def cmd_preview(message: types.Message) -> None:
    if not message.from_user:
        return
    await answer_preview(message, message.from_user.id)
