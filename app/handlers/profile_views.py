"""Profile views: status, preview, test send."""
from __future__ import annotations

from aiogram.types import Message

from app.container import (
    get_child_bot_service,
    get_discussion_service,
    get_footer_service,
    get_profile_service,
)
from app.utils.helpers import is_main_bot_instance


async def answer_status(message: Message, user_id: int) -> None:
    profile_service = get_profile_service()
    child_service = get_child_bot_service()
    config = profile_service.get_profile(user_id, message.bot)
    gif_info = config.get("gif_url") or "(не встановлено)"
    mode = config.get("post_mode", "discussion")
    footer_info = (config.get("channel_footer_text") or "").strip() or "(порожньо)"
    links = config.get("inline_links") or []
    links_lines = []
    for i, item in enumerate(links, 1):
        if (
            isinstance(item, dict)
            and (item.get("label") or "").strip()
            and (item.get("url") or "").strip()
        ):
            links_lines.append(f"  {i}. {item['label']} → {item['url']}")
    links_block = "\n".join(links_lines) if links_lines else "(немає — меню «Посилання в тексті»)"
    ch = config.get("channel_id")
    gr = config.get("group_chat_id")
    pause_line = (
        "Автопости: на паузі — натисніть «Увімкнути» в меню або /resume"
        if profile_service.automation_paused(config)
        else "Автопости: увімкнено — «Пауза» або /pause"
    )
    if mode == "discussion":
        mode_hint = (
            "\n\n💡 Зараз режим «лише чат» — допис у пості каналу не виконується. "
            "Щоб було і в каналі: «⚙️ Режим постів» → «Обидва» або «Лише канал»."
        )
    elif mode == "channel":
        mode_hint = (
            "\n\n💡 Зараз режим «лише канал» — відповіді в чаті обговорень не надсилаються. "
            "Щоб було і в чаті: «Обидва» або «Лише чат»."
        )
    else:
        mode_hint = ""
    bind_h = profile_service.bind_status_plain(config)
    extra_child = ""
    if is_main_bot_instance(message.bot):
        extra_child = child_service.summary_plain(user_id)
    await message.answer(
        f"{bind_h}\n\n"
        f"{extra_child}"
        f"Ваші налаштування:\n\n"
        f"{pause_line}\n\n"
        f"Режим: {profile_service.mode_label(mode)}{mode_hint}\n\n"
        f"Канал ID: {ch or '(не вказано)'}\n"
        f"Чат обговорень ID: {gr or '(не вказано)'}\n\n"
        f"Текст відповіді / підпис:\n{config['text']}\n\n"
        f"GIF/відео: {gif_info}\n\n"
        f"Кнопка: {config['button_text']}\n"
        f"URL кнопки: {config['button_url']}\n\n"
        f"— Футер у каналі (лише текст, без кнопки) —\n"
        f"Абзац: {footer_info}\n"
        f"Посилання в тексті:\n{links_block}\n",
    )


async def answer_preview(message: Message, user_id: int) -> None:
    profile_service = get_profile_service()
    footer_service = get_footer_service()
    discussion_service = get_discussion_service()
    config = profile_service.get_profile(user_id, message.bot)
    keyboard = discussion_service.build_keyboard(config)
    try:
        if config.get("gif_url"):
            await message.answer_animation(
                animation=config["gif_url"],
                caption=f"Прев'ю:\n\n{config['text']}",
                reply_markup=keyboard,
            )
        else:
            await message.answer(f"Прев'ю:\n\n{config['text']}", reply_markup=keyboard)
        footer = footer_service.build_footer_html(config)
        if footer:
            await message.answer(
                "Прев'ю допису в каналі:\n\n" + footer,
                parse_mode="HTML",
                disable_web_page_preview=True,
            )
    except Exception as exc:
        await message.answer(f"Помилка: {exc}")


async def answer_send_test(message: Message, user_id: int) -> None:
    profile_service = get_profile_service()
    discussion_service = get_discussion_service()
    config = profile_service.get_profile(user_id, message.bot)
    gid = config.get("group_chat_id")
    if not gid:
        await message.answer("Спочатку вкажіть ID чату через меню «Прив’язка» або /set_group_id")
        return
    await message.answer("Надсилаю тест у ваш чат обговорень…")
    try:
        await discussion_service.send_test(message.bot, gid, config)
        await message.answer("✅ Надіслано!")
    except Exception as exc:
        await message.answer(f"Помилка: {exc}")
