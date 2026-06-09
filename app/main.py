"""Application entry point."""
from __future__ import annotations

import asyncio

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from app.config import MAIN_BOT_TOKEN
from app.container import get_child_bot_service
from app.handlers import build_router
from app.services.child_bot_service import ALLOWED_UPDATES
from app.utils.logger import get_logger, setup_logging

logger = get_logger(__name__)


def create_dispatcher() -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(build_router())
    return dp


async def main() -> None:
    setup_logging()
    bot = Bot(token=MAIN_BOT_TOKEN)
    dp = create_dispatcher()
    child_service = get_child_bot_service()
    child_service.set_dispatcher(dp)

    logger.info("Бот запущено!")
    tasks: list[asyncio.Task] = [
        asyncio.create_task(dp.start_polling(bot, allowed_updates=ALLOWED_UPDATES)),
        asyncio.create_task(child_service.periodic_sync()),
    ]
    for token in child_service.all_tokens():
        task = child_service.schedule_poll(token)
        if task is not None:
            tasks.append(task)
    try:
        await asyncio.gather(*tasks)
    except asyncio.CancelledError:
        logger.debug("Завершення з gather (зупинка бота).")


if __name__ == "__main__":
    asyncio.run(main())
