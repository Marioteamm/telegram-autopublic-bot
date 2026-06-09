"""Inline keyboard builders (Telegram UI layer)."""
from __future__ import annotations

from aiogram import Bot
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.config import MAX_CHILD_BOTS_PER_USER
from app.container import get_child_bot_service, get_profile_service
from app.utils.helpers import as_int_id, is_main_bot_instance


def mode_inline_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Лише чат обговорень", callback_data="mode:discussion")],
            [InlineKeyboardButton(text="Лише допис у каналі", callback_data="mode:channel")],
            [InlineKeyboardButton(text="Обидва варіанти", callback_data="mode:both")],
        ]
    )


def _back_main_row() -> list[InlineKeyboardButton]:
    return [InlineKeyboardButton(text="« Головне меню", callback_data="pg:main")]


def main_menu_keyboard(
    *, is_main_bot: bool = True, user_id: int | None = None, bot: Bot | None = None
) -> InlineKeyboardMarkup:
    profile_service = get_profile_service()
    child_service = get_child_bot_service()
    bind_btn = "🔗 Прив’язка (ID)"
    if user_id is not None and bot is not None:
        cfg = profile_service.get_profile(user_id, bot)
        ch_mark = "✅" if as_int_id(cfg.get("channel_id")) is not None else "❌"
        gr_mark = "✅" if as_int_id(cfg.get("group_chat_id")) is not None else "❌"
        bind_btn = f"🔗 Прив’язка 📢{ch_mark} 💬{gr_mark}"
    rows: list[list[InlineKeyboardButton]] = [
        [
            InlineKeyboardButton(text="📊 Статус", callback_data="do:status"),
            InlineKeyboardButton(text="👁 Прев’ю", callback_data="do:preview"),
        ],
        [
            InlineKeyboardButton(text="📤 Тест у чат", callback_data="do:send"),
            InlineKeyboardButton(text="⚙️ Режим постів", callback_data="do:mode"),
        ],
        [
            InlineKeyboardButton(text="⏸ Пауза", callback_data="do:pause"),
            InlineKeyboardButton(text="▶️ Увімкнути", callback_data="do:resume"),
        ],
        [
            InlineKeyboardButton(text="✏️ Текст і медіа", callback_data="pg:content"),
            InlineKeyboardButton(text="📌 Футер у каналі", callback_data="pg:chfoot"),
        ],
        [InlineKeyboardButton(text=bind_btn, callback_data="pg:ids")],
    ]
    if is_main_bot and (
        user_id is None or len(child_service.get_owned(user_id)) < MAX_CHILD_BOTS_PER_USER
    ):
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"🤖 Зробити свого бота (макс. {MAX_CHILD_BOTS_PER_USER})",
                    callback_data="do:ownbot",
                )
            ]
        )
    if is_main_bot and user_id is not None and len(child_service.get_owned(user_id)) > 0:
        rows.append(
            [
                InlineKeyboardButton(
                    text="🚫 Мої дочірні боти (відв’язати)",
                    callback_data="pg:ownbots",
                )
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def content_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📝 Текст", callback_data="do:txt"),
                InlineKeyboardButton(text="🎬 GIF / відео", callback_data="do:gif"),
            ],
            [
                InlineKeyboardButton(text="🔘 Кнопка", callback_data="do:btn"),
                InlineKeyboardButton(text="🌐 URL кнопки", callback_data="do:burl"),
            ],
            [_back_main_row()],
        ]
    )


def chfoot_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="¶ Абзац зверху", callback_data="do:ft")],
            [
                InlineKeyboardButton(
                    text="✨ Посилання в тексті (кілька)",
                    callback_data="do:lbulk",
                )
            ],
            [_back_main_row()],
        ]
    )


def ids_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📢 ID каналу", callback_data="do:cid"),
                InlineKeyboardButton(text="💬 ID чату", callback_data="do:gid"),
            ],
            [
                InlineKeyboardButton(text="🚫 Відв’язати канал", callback_data="do:uncid"),
                InlineKeyboardButton(text="🚫 Відв’язати чат", callback_data="do:ungid"),
            ],
            [_back_main_row()],
        ]
    )


def ownbots_menu_keyboard(user_id: int) -> InlineKeyboardMarkup:
    child_service = get_child_bot_service()
    rows: list[list[InlineKeyboardButton]] = []
    for i, it in enumerate(child_service.get_owned(user_id)):
        un = (it.get("username") or "").strip()
        if un and not un.startswith("@"):
            un = "@" + un
        disp = un if un else f"бот #{i + 1}"
        if len(disp) > 36:
            disp = disp[:33] + "…"
        rows.append(
            [InlineKeyboardButton(text=f"{i + 1}. {disp}", callback_data=f"childask:{i}")]
        )
    rows.append(_back_main_row())
    return InlineKeyboardMarkup(inline_keyboard=rows)


def unlink_confirm_keyboard(index: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Так, зняти з сервера",
                    callback_data=f"childunyes:{index}",
                )
            ],
            [InlineKeyboardButton(text="« Назад до списку", callback_data="childunno")],
        ]
    )
