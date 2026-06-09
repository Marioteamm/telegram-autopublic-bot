"""Static and dynamic message texts (Telegram UI layer)."""
from __future__ import annotations

import html

from aiogram import Bot

from app.config import DEV_CREDIT_HTML
from app.container import get_child_bot_service, get_profile_service


def instruction_bot_admin_html() -> str:
    return (
        "<b>Щоб бот міг працювати</b>\n"
        "• У <b>каналі</b>: додайте бота <b>адміністратором</b> і ввімкніть "
        "<b>редагувати повідомлення</b> (для допису в пост).\n"
        "• У <b>чаті обговорень</b> (група, пов’язана з каналом): додайте бота адміном і дозвольте "
        "<b>надсилати повідомлення</b>.\n\n"
    )


def welcome_html(
    *, is_child_bot: bool = False, user_id: int | None = None, bot: Bot | None = None
) -> str:
    profile_service = get_profile_service()
    child_service = get_child_bot_service()
    bind_block = ""
    if user_id is not None and bot is not None:
        bind_block = html.escape(
            profile_service.bind_status_plain(profile_service.get_profile(user_id, bot))
        ) + "\n\n"
    child_block = ""
    if user_id is not None and not is_child_bot:
        child_block = child_service.summary_html(user_id) + "\n\n"
    base = (
        bind_block
        + child_block
        + "<b>🤖 Панель керування</b>\n"
        "<i>Автопости в чаті та допис у каналі — окремо для кожного каналу</i>\n\n"
        "Налаштуйте свій канал і чат обговорень нижче. Реєстрація не потрібна — "
        "ваші параметри зберігаються лише для вашого акаунта.\n\n"
        "<i>Команди /status, /set_text тощо теж працюють.</i>\n\n"
        "💡 Якщо бот «не бачить» канал: перешліть сюди <b>будь-який пост з каналу</b> — ID підставиться автоматично."
    )
    if is_child_bot:
        return base + DEV_CREDIT_HTML
    return base
