"""Settings, callbacks, FSM flows, and slash commands."""
from __future__ import annotations

import html

from aiogram import F, Router, types
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from app.config import MAX_CHILD_BOTS_PER_USER
from app.container import get_child_bot_service, get_profile_service
from app.handlers.profile_views import answer_preview, answer_send_test, answer_status
from app.services.validation_service import is_valid_url, parse_inline_links_bulk
from app.states import EditStates, OwnBotStates
from app.ui.keyboards import (
    chfoot_menu_keyboard,
    content_menu_keyboard,
    ids_menu_keyboard,
    main_menu_keyboard,
    mode_inline_keyboard,
    ownbots_menu_keyboard,
)
from app.ui.menu import edit_or_send_menu
from app.ui.texts import instruction_bot_admin_html, welcome_html
from app.utils.helpers import is_main_bot_instance, parse_id_from_command

router = Router(name="settings")


@router.callback_query(F.data.startswith("pg:"))
async def cb_submenu(query: types.CallbackQuery) -> None:
    if not query.from_user:
        await query.answer()
        return
    page = (query.data or "").split(":", 1)[1]
    profile_service = get_profile_service()
    child_service = get_child_bot_service()
    uid = query.from_user.id

    if page == "ownbots":
        if not is_main_bot_instance(query.bot):
            await query.answer("Лише в основному боті.", show_alert=True)
            return
        items = child_service.get_owned(uid)
        if not items:
            await query.answer("Дочірніх ботів уже немає.", show_alert=True)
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
            "Спочатку оберіть <b>якого саме</b> бота (кнопка 1 або 2), потім підтвердіть.\n\n"
            "Після підтвердження токен повністю прибирається з бази на цьому сервері, polling зупиняється.\n\n"
            "Токен у @BotFather залишається вашим — за потреби підключіть знову.",
            ownbots_menu_keyboard(uid),
        )
        return

    await query.answer()
    if page == "main":
        main = is_main_bot_instance(query.bot)
        await edit_or_send_menu(
            query,
            welcome_html(is_child_bot=not main, user_id=uid, bot=query.bot),
            main_menu_keyboard(is_main_bot=main, user_id=uid, bot=query.bot),
        )
        return
    if page == "content":
        cfg = profile_service.get_profile(uid, query.bot)
        await edit_or_send_menu(
            query,
            f"{html.escape(profile_service.bind_status_plain(cfg))}\n\n"
            "<b>✏️ Текст і медіа</b>\n\n"
            "• <b>Текст</b> — що бот надсилає у відповідь у чаті обговорень (і в прев’ю).\n"
            "• <b>GIF / відео</b> — медіа в тій відповіді (можна файл або посилання).\n"
            "• <b>Кнопка</b> — текст на інлайн-кнопці під повідомленням у чаті.\n"
            "• <b>URL кнопки</b> — куди веде кнопка (https://…).\n\n"
            "Оберіть пункт нижче або /cancel у кроках редагування.",
            content_menu_keyboard(),
        )
        return
    if page == "chfoot":
        cfg = profile_service.get_profile(uid, query.bot)
        await edit_or_send_menu(
            query,
            f"{html.escape(profile_service.bind_status_plain(cfg))}\n\n"
            "<b>📌 Футер у каналі</b>\n\n"
            "Тут налаштовується текст <b>усередині поста каналу</b> (рядок з посиланнями, без великої кнопки). "
            "Велика кнопка лишається для <b>чату обговорень</b>.\n\n"
            + instruction_bot_admin_html()
            + "Для допису в пості бот у каналі має бути адміном із правом "
            "<b>редагувати повідомлення</b>.\n\n"
            "Оберіть дію нижче.",
            chfoot_menu_keyboard(),
        )
        return
    if page == "ids":
        cfg = profile_service.get_profile(uid, query.bot)
        await edit_or_send_menu(
            query,
            f"{html.escape(profile_service.bind_status_plain(cfg))}\n\n"
            "<b>🔗 Прив’язка ID</b>\n\n"
            + instruction_bot_admin_html()
            + "Вкажіть числові ID (зазвичай <code>-100…</code>). "
            "Швидко: додайте бота в канал і перешліть сюди <b>будь-який пост з каналу</b> — ID каналу підставиться.\n"
            "ID чату: @userinfobot або подібні боти в тій групі.\n\n"
            "Скинути прив’язку: кнопки «Відв’язати» або "
            "<code>/unset_channel_id</code> / <code>/unset_group_id</code>.",
            ids_menu_keyboard(),
        )


@router.callback_query(F.data.startswith("do:"))
async def cb_action(query: types.CallbackQuery, state: FSMContext) -> None:
    if not query.from_user:
        await query.answer()
        return
    profile_service = get_profile_service()
    child_service = get_child_bot_service()
    act = (query.data or "").split(":", 1)[1]
    uid = query.from_user.id
    msg = query.message
    if not msg:
        await query.answer()
        return

    if act == "status":
        await query.answer()
        await answer_status(msg, uid)
        return
    if act == "preview":
        await query.answer()
        await answer_preview(msg, uid)
        return
    if act == "send":
        await query.answer()
        await answer_send_test(msg, uid)
        return
    if act == "mode":
        await query.answer()
        cfg = profile_service.get_profile(uid, query.bot)
        bind = html.escape(profile_service.bind_status_plain(cfg))
        await msg.answer(
            f"{bind}\n\n"
            "<b>Режим постів</b>\n\n"
            "• <b>Лише чат</b> — відповідь у групі обговорень (текст/GIF + кнопка).\n"
            "• <b>Лише канал</b> — допис у пості каналу (футер + посилання в тексті).\n"
            "• <b>Обидва</b> — і відповідь у чаті, і допис у каналі.\n\n"
            + instruction_bot_admin_html()
            + "Оберіть варіант нижче.",
            parse_mode="HTML",
            reply_markup=mode_inline_keyboard(),
        )
        return
    if act == "pause":
        await query.answer("На паузі")
        profile = profile_service.get_profile(uid, query.bot)
        profile["paused"] = True
        profile_service.save_profile(uid, profile, query.bot)
        await msg.answer(
            "⏸ Автоматичні відповіді та дописи для вас на паузі.\n"
            "Інші користувачі бота не зачіпаються. Команди та ручний тест працюють."
        )
        return
    if act == "resume":
        await query.answer("Увімкнено")
        profile = profile_service.get_profile(uid, query.bot)
        profile["paused"] = False
        profile_service.save_profile(uid, profile, query.bot)
        await msg.answer("▶️ Автопости знову увімкнені для вашого профілю.")
        return
    if act == "ownbot":
        if not is_main_bot_instance(query.bot):
            await query.answer("Це доступно лише в основному боті.", show_alert=True)
            return
        if len(child_service.get_owned(uid)) >= MAX_CHILD_BOTS_PER_USER:
            await query.answer(
                f"Уже {MAX_CHILD_BOTS_PER_USER} боти на акаунт — ліміт сервера.",
                show_alert=True,
            )
            return
        await query.answer()
        await state.set_state(OwnBotStates.waiting_token)
        nown = len(child_service.get_owned(uid))
        await msg.answer(
            f"Зараз підключено ваших ботів: <b>{nown}/{MAX_CHILD_BOTS_PER_USER}</b>.\n\n"
            "Надішліть <b>токен бота</b> від @BotFather (формат: <code>your_bot_id:your_secret</code>).\n\n"
            "Окремий профіль для цього бота; рядок <b>DEV: DeepLish</b> лише в "
            "<b>головному меню</b> дочірнього бота.\n\n"
            "<i>Токен — як пароль: не публікуйте його.</i>\n\n"
            "/cancel — скасувати.",
            parse_mode="HTML",
        )
        return

    prompts = {
        "txt": (
            EditStates.waiting_text,
            "<b>Текст відповіді</b>\n\n"
            "Цей текст показується в <b>чаті обговорень</b> під постом каналу (і в прев’ю).\n\n"
            "Надішліть новий текст одним повідомленням або /cancel.",
        ),
        "gif": (
            EditStates.waiting_gif,
            "<b>GIF / відео</b>\n\n"
            "Надішліть файл GIF/відео або пряме посилання на файл (mp4, gif).\n"
            "Порожній крок: /cancel",
        ),
        "btn": (
            EditStates.waiting_button_text,
            "<b>Текст інлайн-кнопки</b>\n\n"
            "Короткий напис на кнопці під повідомленням у <b>чаті</b> (не в каналі).\n\n"
            "Надішліть текст або /cancel.",
        ),
        "burl": (
            EditStates.waiting_button_url,
            "<b>Посилання кнопки</b>\n\n"
            "Має починатися з <code>https://</code>, <code>http://</code> або <code>tg://</code>.\n\n"
            "Надішліть посилання або /cancel.",
        ),
        "ft": (
            EditStates.waiting_channel_footer,
            "<b>Абзац у футері каналу</b>\n\n"
            "Текст <b>над</b> рядком посилань у пості каналу. "
            "Бот має бути адміном каналу з правом <b>редагувати повідомлення</b>.\n\n"
            "Надішліть текст або /cancel. Щоб очистити: один символ <code>-</code>",
        ),
        "cid": (
            EditStates.waiting_channel_id_input,
            "<b>ID каналу</b>\n\n"
            "1) Додайте бота в канал <b>адміністратором</b> (право редагувати повідомлення).\n"
            "2) Надішліть число, наприклад <code>-1001234567890</code>, або перешліть сюди пост з каналу — ID підставиться.\n\n"
            "/cancel — скасувати.",
        ),
        "gid": (
            EditStates.waiting_group_id_input,
            "<b>ID чату обговорень</b>\n\n"
            "Це <b>група</b>, пов’язана з каналом (де коментарі до постів).\n"
            "1) Додайте бота в цю групу <b>адміном</b> з правом надсилати повідомлення.\n"
            "2) Надішліть одне число (зазвичай <code>-100…</code>), можна подивитися через @userinfobot у цій групі.\n\n"
            "/cancel — скасувати.",
        ),
    }
    if act in prompts:
        st, text = prompts[act]
        await query.answer()
        await state.set_state(st)
        await msg.answer(text, parse_mode="HTML")
        return
    if act == "lbulk":
        await query.answer()
        await _prompt_inline_links_bulk(msg, state)
        return
    if act == "uncid":
        await query.answer("Канал відв’язано")
        profile = profile_service.get_profile(uid, query.bot)
        had = profile.get("channel_id")
        profile["channel_id"] = None
        profile_service.save_profile(uid, profile, query.bot)
        await msg.answer(
            "🚫 Канал відв’язано від вашого профілю."
            + (f"\n\nБуло: <code>{had}</code>" if had is not None else "")
            + "\n\nЩоб оновити галочки 📢/💬 на кнопці прив’язки — «« Головне меню».",
            parse_mode="HTML",
        )
        return
    if act == "ungid":
        await query.answer("Чат відв’язано")
        profile = profile_service.get_profile(uid, query.bot)
        had = profile.get("group_chat_id")
        profile["group_chat_id"] = None
        profile_service.save_profile(uid, profile, query.bot)
        await msg.answer(
            "🚫 Чат обговорень відв’язано від вашого профілю."
            + (f"\n\nБуло: <code>{had}</code>" if had is not None else "")
            + "\n\nЩоб оновити галочки 📢/💬 на кнопці прив’язки — «« Головне меню».",
            parse_mode="HTML",
        )
        return
    await query.answer()


@router.callback_query(F.data.startswith("mode:"))
async def on_mode_callback(query: types.CallbackQuery) -> None:
    profile_service = get_profile_service()
    if not query.from_user:
        await query.answer()
        return
    mode = (query.data or "").split(":", 1)[1]
    if mode not in ("discussion", "channel", "both"):
        await query.answer()
        return
    profile = profile_service.get_profile(query.from_user.id, query.bot)
    profile["post_mode"] = mode
    profile_service.save_profile(query.from_user.id, profile, query.bot)
    await query.answer("Збережено")
    if query.message:
        try:
            await query.message.edit_reply_markup(reply_markup=None)
        except TelegramBadRequest:
            pass
        await query.message.answer(f"Режим: {profile_service.mode_label(mode)}")


# --- Slash commands ---


@router.message(Command("set_channel_id"))
async def cmd_set_channel_id(message: types.Message) -> None:
    profile_service = get_profile_service()
    if not message.from_user:
        return
    cid = parse_id_from_command(message.text)
    if cid is None:
        await message.answer(
            "Надішліть: /set_channel_id -100xxxxxxxxxx\n"
            "ID каналу: додайте бота адміном у канал, перешліть пост з каналу в @userinfobot або подивіться через бота."
        )
        return
    if profile_service.channel_taken(cid, message.from_user.id, message.bot):
        await message.answer("Цей канал уже прив’язаний до іншого користувача бота.")
        return
    profile = profile_service.get_profile(message.from_user.id, message.bot)
    profile["channel_id"] = cid
    profile_service.save_profile(message.from_user.id, profile, message.bot)
    await message.answer(f"Канал збережено: {cid}")


@router.message(Command("set_group_id"))
async def cmd_set_group_id(message: types.Message) -> None:
    profile_service = get_profile_service()
    if not message.from_user:
        return
    gid = parse_id_from_command(message.text)
    if gid is None:
        await message.answer(
            "Надішліть: /set_group_id -100xxxxxxxxxx (ID групи обговорень, пов’язаної з каналом)."
        )
        return
    if profile_service.group_taken(gid, message.from_user.id, message.bot):
        await message.answer("Цей чат уже прив’язаний до іншого користувача бота.")
        return
    profile = profile_service.get_profile(message.from_user.id, message.bot)
    profile["group_chat_id"] = gid
    profile_service.save_profile(message.from_user.id, profile, message.bot)
    await message.answer(f"Чат обговорень збережено: {gid}")


@router.message(Command("unset_channel_id"))
async def cmd_unset_channel_id(message: types.Message) -> None:
    profile_service = get_profile_service()
    if not message.from_user:
        return
    profile = profile_service.get_profile(message.from_user.id, message.bot)
    had = profile.get("channel_id")
    profile["channel_id"] = None
    profile_service.save_profile(message.from_user.id, profile, message.bot)
    if had is None:
        await message.answer("Канал уже не був прив’язаний.")
    else:
        await message.answer(f"🚫 Канал відв’язано. Було: {had}")


@router.message(Command("unset_group_id"))
async def cmd_unset_group_id(message: types.Message) -> None:
    profile_service = get_profile_service()
    if not message.from_user:
        return
    profile = profile_service.get_profile(message.from_user.id, message.bot)
    had = profile.get("group_chat_id")
    profile["group_chat_id"] = None
    profile_service.save_profile(message.from_user.id, profile, message.bot)
    if had is None:
        await message.answer("Чат обговорень уже не був прив’язаний.")
    else:
        await message.answer(f"🚫 Чат обговорень відв’язано. Було: {had}")


@router.message(Command("pause"))
async def cmd_pause(message: types.Message) -> None:
    profile_service = get_profile_service()
    if not message.from_user:
        return
    profile = profile_service.get_profile(message.from_user.id, message.bot)
    profile["paused"] = True
    profile_service.save_profile(message.from_user.id, profile, message.bot)
    await message.answer(
        "Автоматичні відповіді та дописи в каналі для вас на паузі.\n"
        "Інші користувачі бота не зачіпаються. Команди (/send, /status, …) працюють.\n"
        "Щоб відновити: /resume"
    )


@router.message(Command("resume"))
async def cmd_resume(message: types.Message) -> None:
    profile_service = get_profile_service()
    if not message.from_user:
        return
    profile = profile_service.get_profile(message.from_user.id, message.bot)
    profile["paused"] = False
    profile_service.save_profile(message.from_user.id, profile, message.bot)
    await message.answer("Автопости знову увімкнені для вашого профілю.")


@router.message(Command("set_text"))
async def cmd_set_text(message: types.Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.set_state(EditStates.waiting_text)
    await message.answer("Надішліть новий текст (або /cancel):")


@router.message(EditStates.waiting_text)
async def process_text(message: types.Message, state: FSMContext) -> None:
    profile_service = get_profile_service()
    if not message.from_user:
        return
    if message.text == "/cancel":
        await state.clear()
        await message.answer("Скасовано.")
        return
    profile = profile_service.get_profile(message.from_user.id, message.bot)
    profile["text"] = message.text
    profile_service.save_profile(message.from_user.id, profile, message.bot)
    await state.clear()
    await message.answer("Текст оновлено!")


@router.message(Command("set_gif"))
async def cmd_set_gif(message: types.Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.set_state(EditStates.waiting_gif)
    await message.answer("Надішліть GIF/відео або посилання (або /cancel):")


@router.message(EditStates.waiting_gif, F.animation)
async def process_gif_file(message: types.Message, state: FSMContext) -> None:
    profile_service = get_profile_service()
    if not message.from_user:
        return
    profile = profile_service.get_profile(message.from_user.id, message.bot)
    profile["gif_url"] = message.animation.file_id  # type: ignore[union-attr]
    profile_service.save_profile(message.from_user.id, profile, message.bot)
    await state.clear()
    await message.answer("GIF оновлено!")


@router.message(EditStates.waiting_gif, F.video)
async def process_video_file(message: types.Message, state: FSMContext) -> None:
    profile_service = get_profile_service()
    if not message.from_user:
        return
    profile = profile_service.get_profile(message.from_user.id, message.bot)
    profile["gif_url"] = message.video.file_id  # type: ignore[union-attr]
    profile_service.save_profile(message.from_user.id, profile, message.bot)
    await state.clear()
    await message.answer("Відео оновлено!")


@router.message(EditStates.waiting_gif, F.text)
async def process_gif_url(message: types.Message, state: FSMContext) -> None:
    profile_service = get_profile_service()
    if not message.from_user:
        return
    if message.text == "/cancel":
        await state.clear()
        await message.answer("Скасовано.")
        return
    profile = profile_service.get_profile(message.from_user.id, message.bot)
    profile["gif_url"] = message.text.strip()
    profile_service.save_profile(message.from_user.id, profile, message.bot)
    await state.clear()
    await message.answer("Посилання оновлено!")


@router.message(Command("set_button"))
async def cmd_set_button(message: types.Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.set_state(EditStates.waiting_button_text)
    await message.answer("Надішліть новий текст кнопки (або /cancel):")


@router.message(EditStates.waiting_button_text)
async def process_button_text(message: types.Message, state: FSMContext) -> None:
    profile_service = get_profile_service()
    if not message.from_user:
        return
    if message.text == "/cancel":
        await state.clear()
        await message.answer("Скасовано.")
        return
    profile = profile_service.get_profile(message.from_user.id, message.bot)
    profile["button_text"] = message.text
    profile_service.save_profile(message.from_user.id, profile, message.bot)
    await state.clear()
    await message.answer("Текст кнопки оновлено!")


@router.message(Command("set_url"))
async def cmd_set_url(message: types.Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.set_state(EditStates.waiting_button_url)
    await message.answer("Надішліть нове посилання (або /cancel):")


@router.message(EditStates.waiting_button_url)
async def process_button_url(message: types.Message, state: FSMContext) -> None:
    profile_service = get_profile_service()
    if not message.from_user:
        return
    if message.text == "/cancel":
        await state.clear()
        await message.answer("Скасовано.")
        return
    url = message.text.strip()
    if not is_valid_url(url):
        await message.answer("Некоректне посилання.")
        return
    profile = profile_service.get_profile(message.from_user.id, message.bot)
    profile["button_url"] = url
    profile_service.save_profile(message.from_user.id, profile, message.bot)
    await state.clear()
    await message.answer("Посилання оновлено!")


@router.message(Command("set_mode"))
async def cmd_set_mode(message: types.Message) -> None:
    profile_service = get_profile_service()
    if not message.from_user:
        return
    cfg = profile_service.get_profile(message.from_user.id, message.bot)
    bind = html.escape(profile_service.bind_status_plain(cfg))
    await message.answer(
        f"{bind}\n\n"
        "<b>Режим постів</b>\n\n"
        "• <b>Лише чат</b> — відповідь у групі обговорень (текст/GIF + кнопка).\n"
        "• <b>Лише канал</b> — допис у пості каналу (футер + посилання в тексті).\n"
        "• <b>Обидва</b> — і відповідь у чаті, і допис у каналі.\n\n"
        + instruction_bot_admin_html()
        + "Оберіть варіант нижче.",
        parse_mode="HTML",
        reply_markup=mode_inline_keyboard(),
    )


@router.message(Command("set_channel_footer"))
async def cmd_set_channel_footer(message: types.Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await state.set_state(EditStates.waiting_channel_footer)
    await message.answer(
        "<b>Абзац у футері каналу</b>\n\n"
        "Текст над рядком посилань у пості каналу. "
        "Бот має бути адміном із правом <b>редагувати повідомлення</b>.\n\n"
        "Надішліть текст або /cancel. Щоб прибрати: один символ <code>-</code>",
        parse_mode="HTML",
    )


@router.message(EditStates.waiting_channel_footer)
async def process_channel_footer(message: types.Message, state: FSMContext) -> None:
    profile_service = get_profile_service()
    if not message.from_user:
        return
    if message.text == "/cancel":
        await state.clear()
        await message.answer("Скасовано.")
        return
    if not message.text:
        await message.answer("Надішліть текст або /cancel.")
        return
    profile = profile_service.get_profile(message.from_user.id, message.bot)
    profile["channel_footer_text"] = "" if message.text.strip() == "-" else message.text
    profile_service.save_profile(message.from_user.id, profile, message.bot)
    await state.clear()
    await message.answer("Абзац для каналу оновлено!")


async def _prompt_inline_links_bulk(message: types.Message, state: FSMContext) -> None:
    await state.set_state(EditStates.waiting_inline_links_bulk)
    await message.answer(
        "<b>Посилання в тексті каналу</b>\n\n"
        "Цей блок з’являється <b>в пості каналу</b> (рядок із кількома клікабельними словами, без великої кнопки). "
        "Кнопка з меню «Текст і медіа» лишається для <b>чату обговорень</b>.\n\n"
        "<b>Що зробити</b>\n"
        "1) Канал прив’язано, режим «канал» або «обидва».\n"
        "2) Бот — адмін каналу з правом <b>редагувати повідомлення</b>.\n\n"
        "<b>Формат</b> — кожен рядок: <code>Назва | URL</code> (назва може містити пробіли).\n\n"
        "Приклад:\n"
        "<code>DeepLish | https://t.me/your_channel\n"
        "BINGX | https://bingx.com/...</code>\n\n"
        "У пості вони будуть одним рядком через кому.\n"
        "Очистити список: один символ <code>-</code>\n"
        "/cancel — скасувати.",
        parse_mode="HTML",
    )


@router.message(Command("set_channel_links"))
async def cmd_set_channel_links(message: types.Message, state: FSMContext) -> None:
    if not message.from_user:
        return
    await _prompt_inline_links_bulk(message, state)


@router.message(EditStates.waiting_inline_links_bulk, F.text)
async def process_inline_links_bulk(message: types.Message, state: FSMContext) -> None:
    profile_service = get_profile_service()
    if not message.from_user:
        return
    if message.text == "/cancel":
        await state.clear()
        await message.answer("Скасовано.")
        return
    if not message.text:
        await message.answer("Надішліть текст або /cancel.")
        return
    if message.text.strip() == "-":
        profile = profile_service.get_profile(message.from_user.id, message.bot)
        profile["inline_links"] = []
        profile_service.save_profile(message.from_user.id, profile, message.bot)
        await state.clear()
        await message.answer("Список посилань у каналі очищено.")
        return
    parsed = parse_inline_links_bulk(message.text)
    if not parsed:
        await message.answer(
            "Не вдалося розпізнати рядки. Потрібен формат: Назва | URL (http/https/tg://).\n"
            "Спробуйте ще або /cancel."
        )
        return
    profile = profile_service.get_profile(message.from_user.id, message.bot)
    profile["inline_links"] = parsed
    profile_service.save_profile(message.from_user.id, profile, message.bot)
    await state.clear()
    await message.answer(
        f"Збережено посилань: {len(parsed)}. Перевірте прев’ю футера в /preview або в меню."
    )


@router.message(EditStates.waiting_channel_id_input, F.text)
async def process_channel_id_input(message: types.Message, state: FSMContext) -> None:
    profile_service = get_profile_service()
    if not message.from_user:
        return
    if message.text == "/cancel":
        await state.clear()
        await message.answer("Скасовано.")
        return
    try:
        cid = int(message.text.strip())
    except ValueError:
        await message.answer("Надішліть одне число (наприклад -100…) або /cancel.")
        return
    if profile_service.channel_taken(cid, message.from_user.id, message.bot):
        await message.answer("Цей канал уже прив’язаний до іншого користувача бота.")
        return
    profile = profile_service.get_profile(message.from_user.id, message.bot)
    profile["channel_id"] = cid
    profile_service.save_profile(message.from_user.id, profile, message.bot)
    await state.clear()
    await message.answer(f"✅ Канал збережено: <code>{cid}</code>", parse_mode="HTML")


@router.message(EditStates.waiting_group_id_input, F.text)
async def process_group_id_input(message: types.Message, state: FSMContext) -> None:
    profile_service = get_profile_service()
    if not message.from_user:
        return
    if message.text == "/cancel":
        await state.clear()
        await message.answer("Скасовано.")
        return
    try:
        gid = int(message.text.strip())
    except ValueError:
        await message.answer("Надішліть одне число або /cancel.")
        return
    if profile_service.group_taken(gid, message.from_user.id, message.bot):
        await message.answer("Цей чат уже прив’язаний до іншого користувача бота.")
        return
    profile = profile_service.get_profile(message.from_user.id, message.bot)
    profile["group_chat_id"] = gid
    profile_service.save_profile(message.from_user.id, profile, message.bot)
    await state.clear()
    await message.answer(f"✅ Чат обговорень збережено: <code>{gid}</code>", parse_mode="HTML")
