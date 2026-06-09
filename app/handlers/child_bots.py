"""Child bot registration and unlink handlers."""
from __future__ import annotations

import html

from aiogram import F, Router, types
from aiogram.enums import ChatType
from aiogram.fsm.context import FSMContext
from aiogram import Bot

from app.config import BOTFATHER_TOKEN_RE, MAX_CHILD_BOTS_PER_USER
from app.container import get_child_bot_service
from app.states import OwnBotStates
from app.ui.keyboards import main_menu_keyboard, ownbots_menu_keyboard, unlink_confirm_keyboard
from app.ui.menu import edit_or_send_menu
from app.ui.texts import welcome_html
from app.utils.helpers import is_main_bot_instance

router = Router(name="child_bots")


@router.callback_query(F.data.startswith("childask:"))
async def cb_child_ask_unlink(query: types.CallbackQuery) -> None:
    if not query.from_user:
        await query.answer()
        return
    if not is_main_bot_instance(query.bot):
        await query.answer("Лише в основному боті.", show_alert=True)
        return
    try:
        idx = int((query.data or "").split(":", 1)[1])
    except (IndexError, ValueError):
        await query.answer("Помилка кнопки.", show_alert=True)
        return
    child_service = get_child_bot_service()
    uid = query.from_user.id
    entry = child_service.get_owned_entry(uid, idx)
    if entry is None:
        await query.answer("Немає такого бота — оновіть меню.", show_alert=True)
        return
    un = (entry.get("username") or "").strip()
    if un and not un.startswith("@"):
        un = "@" + un
    label = html.escape(un) if un else f"бот #{idx + 1}"
    body = (
        f"<b>Підтвердження</b>\n\n"
        f"Повністю зняти з сервера <b>{label}</b>?\n\n"
        "Токен буде видалено з усіх записів у <code>config.json</code>, профіль <code>child:…</code> "
        "очищено, <b>long polling зупиниться</b> на цьому процесі — бот не отримуватиме оновлення через цей сервер."
    )
    await query.answer()
    await edit_or_send_menu(query, body, unlink_confirm_keyboard(idx))


@router.callback_query(F.data == "childunno")
async def cb_child_unlink_back(query: types.CallbackQuery) -> None:
    if not query.from_user:
        await query.answer()
        return
    if not is_main_bot_instance(query.bot):
        await query.answer("Лише в основному боті.", show_alert=True)
        return
    child_service = get_child_bot_service()
    uid = query.from_user.id
    if not child_service.get_owned(uid):
        await query.answer()
        await edit_or_send_menu(
            query,
            welcome_html(is_child_bot=False, user_id=uid, bot=query.bot),
            main_menu_keyboard(is_main_bot=True, user_id=uid, bot=query.bot),
        )
        return
    await query.answer()
    await edit_or_send_menu(
        query,
        f"{child_service.summary_html(uid)}\n\n"
        "<b>Відв’язати дочірнього бота</b>\n\n"
        "Оберіть бота (1 або 2), потім підтвердіть.",
        ownbots_menu_keyboard(uid),
    )


@router.callback_query(F.data.startswith("childunyes:"))
async def cb_child_unlink_confirm(query: types.CallbackQuery) -> None:
    if not query.from_user:
        await query.answer()
        return
    if not is_main_bot_instance(query.bot):
        await query.answer("Лише в основному боті.", show_alert=True)
        return
    try:
        idx = int((query.data or "").split(":", 1)[1])
    except (IndexError, ValueError):
        await query.answer("Помилка кнопки.", show_alert=True)
        return
    child_service = get_child_bot_service()
    uid = query.from_user.id
    ok, _ = child_service.remove_by_index(uid, idx)
    if not ok:
        await query.answer("Не вдалося відв’язати — оновіть меню (/start).", show_alert=True)
        return
    await query.answer("Знято з сервера, polling зупинено.")
    await edit_or_send_menu(
        query,
        welcome_html(is_child_bot=False, user_id=uid, bot=query.bot),
        main_menu_keyboard(is_main_bot=True, user_id=uid, bot=query.bot),
    )


@router.message(OwnBotStates.waiting_token, F.text)
async def process_own_bot_token(message: types.Message, state: FSMContext) -> None:
    if not message.from_user or message.chat.type != ChatType.PRIVATE:
        return
    if not is_main_bot_instance(message.bot):
        await state.clear()
        return
    if message.text == "/cancel":
        await state.clear()
        await message.answer("Скасовано.")
        return
    token = (message.text or "").strip()
    if not BOTFATHER_TOKEN_RE.match(token):
        await message.answer(
            "Схоже, це не токен від BotFather. Потрібен рядок на кшталт "
            "<code>your_bot_id:your_secret</code> або /cancel",
            parse_mode="HTML",
        )
        return
    child_service = get_child_bot_service()
    probe = Bot(token=token)
    try:
        me = await probe.get_me()
    except Exception as exc:
        await message.answer(
            f"Telegram не прийняв токен. Перевірте в @BotFather і спробуйте ще.\n<code>{exc}</code>",
            parse_mode="HTML",
        )
        return
    finally:
        await probe.session.close()
    ok, err_msg = child_service.add_token(token, message.from_user.id, me.username)
    if not ok:
        await message.answer(err_msg, parse_mode="HTML")
        return
    await state.clear()
    uname = f"@{me.username}" if me.username else (me.first_name or "бот")
    await message.answer(
        f"✅ Підключено {uname}.\n\n"
        "У цього бота — <b>окремий профіль</b> (канал/чат/текст): зміни в основному боті сюди не копіюються і навпаки. "
        "Підпис DEV лише в головному меню цього бота, не в постах.\n\n"
        "Якщо «нічого не відбувається»: налаштуйте прив’язку тут саме, «⚙️ Режим постів», "
        "і додайте <b>цей</b> бота адміном у канал і чат з потрібними правами.",
        parse_mode="HTML",
    )
    child_service.schedule_poll(token)
