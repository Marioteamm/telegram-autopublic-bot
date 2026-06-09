"""Telegram update handlers."""
from __future__ import annotations

from aiogram import Router

from app.handlers import channels, child_bots, profile, settings, start
from app.middlewares.auto_register import AutoRegisterMiddleware


def build_router() -> Router:
    router = Router(name="root")
    router.message.middleware(AutoRegisterMiddleware())
    router.callback_query.middleware(AutoRegisterMiddleware())
    router.include_router(start.router)
    router.include_router(child_bots.router)
    router.include_router(settings.router)
    router.include_router(profile.router)
    router.include_router(channels.router)
    return router
