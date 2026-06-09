"""Channel and discussion group automation handlers."""
from __future__ import annotations

from aiogram import F, Router, types
from aiogram.enums import ChatType

from app.container import get_footer_service, get_profile_service, get_discussion_service
from app.utils.helpers import channel_id_from_forward
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = Router(name="channels")


@router.message(
    F.chat.type == ChatType.PRIVATE,
    lambda m: channel_id_from_forward(m) is not None,
)
async def bind_channel_from_forward(message: types.Message) -> None:
    profile_service = get_profile_service()
    if not message.from_user:
        return
    cid = channel_id_from_forward(message)
    if cid is None:
        return
    if profile_service.channel_taken(cid, message.from_user.id, message.bot):
        await message.answer("Цей канал уже прив’язаний до іншого користувача бота.")
        return
    profile = profile_service.get_profile(message.from_user.id, message.bot)
    profile["channel_id"] = int(cid)
    profile_service.save_profile(message.from_user.id, profile, message.bot)
    await message.answer(
        f"✅ Канал прив’язано за пересланим постом:\n<code>{cid}</code>\n\n"
        "Перевірте: /status → режим має бути «канал» або «обидва», бот — адмін у каналі з правом редагувати повідомлення.",
        parse_mode="HTML",
    )


@router.channel_post()
async def on_channel_post(message: types.Message) -> None:
    profile_service = get_profile_service()
    footer_service = get_footer_service()
    bot = message.bot
    uname = getattr(bot, "username", None) or "?"
    logger.info(
        "channel_post: bot=@%s id=%s chat_id=%s msg=%s",
        uname,
        bot.id,
        message.chat.id,
        message.message_id,
    )
    uid = profile_service.find_user_by_channel(message.chat.id, bot)
    if uid is None:
        logger.warning(
            "channel_post без профілю: chat_id=%s (перевірте channel_id у /status або перешліть пост з каналу в бота)",
            message.chat.id,
        )
        return
    config = profile_service.get_profile(uid, bot)
    if profile_service.automation_paused(config):
        logger.info("channel_post пропущено — uid=%s на паузі", uid)
        return
    mode = config.get("post_mode", "discussion")
    if mode not in ("channel", "both"):
        logger.info(
            "channel_post пропущено — uid=%s режим=%s (потрібні «канал» або «обидва»)",
            uid,
            mode,
        )
        return
    try:
        await footer_service.append_to_channel_post(message, config)
    except Exception as exc:
        logger.error("channel_post: %s", exc)


@router.message(F.chat.type.in_({"group", "supergroup"}))
async def on_group_message(message: types.Message) -> None:
    if not message.sender_chat:
        return
    profile_service = get_profile_service()
    discussion_service = get_discussion_service()
    bot = message.bot
    uname = getattr(bot, "username", None) or "?"
    logger.info(
        "група: bot=@%s group_id=%s sender_chat_id=%s msg=%s",
        uname,
        message.chat.id,
        message.sender_chat.id,
        message.message_id,
    )
    uid = profile_service.find_user_by_group_and_channel(
        message.chat.id, message.sender_chat.id, bot
    )
    if uid is None:
        logger.info(
            "група: немає профілю для group=%s + channel=%s (перевірте ID у /status)",
            message.chat.id,
            message.sender_chat.id,
        )
        return
    config = profile_service.get_profile(uid, bot)
    if profile_service.automation_paused(config):
        logger.info("група: пропущено — uid=%s на паузі", uid)
        return
    mode = config.get("post_mode", "discussion")
    if mode not in ("discussion", "both"):
        logger.info(
            "група: пропущено — uid=%s режим=%s (потрібні «чат» або «обидва»)",
            uid,
            mode,
        )
        return
    logger.info("Пост каналу в чаті — uid=%s message_id=%s", uid, message.message_id)
    try:
        await discussion_service.reply_to_channel_post(message, config)
    except Exception as exc:
        logger.error("Помилка: %s", exc)
