"""Start and main menu entry points."""
from __future__ import annotations

from aiogram import Router, types
from aiogram.enums import ChatType
from aiogram.filters import Command

from app.ui.keyboards import main_menu_keyboard
from app.ui.texts import welcome_html
from app.utils.helpers import is_main_bot_instance

router = Router(name="start")


@router.message(Command("start"))
@router.message(Command("menu"))
async def cmd_start(message: types.Message) -> None:
    if not message.from_user or message.chat.type != ChatType.PRIVATE:
        await message.answer("Відкрийте бота в приватних повідомленнях (особистий чат з ботом).")
        return
    main = is_main_bot_instance(message.bot)
    uid = message.from_user.id
    await message.answer(
        welcome_html(is_child_bot=not main, user_id=uid, bot=message.bot),
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(is_main_bot=main, user_id=uid, bot=message.bot),
    )
