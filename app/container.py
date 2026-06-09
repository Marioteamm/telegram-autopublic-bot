"""Dependency injection container."""
from __future__ import annotations

from functools import lru_cache

from app.services.child_bot_service import ChildBotService
from app.services.discussion_service import DiscussionService
from app.services.footer_service import FooterService
from app.services.profile_service import ProfileService
from app.storage.database import get_repository, reset_repository


@lru_cache
def get_profile_service() -> ProfileService:
    return ProfileService(get_repository())


@lru_cache
def get_child_bot_service() -> ChildBotService:
    return ChildBotService(get_repository())


@lru_cache
def get_footer_service() -> FooterService:
    return FooterService()


@lru_cache
def get_discussion_service() -> DiscussionService:
    return DiscussionService()


def reset_container() -> None:
    """Clear cached services (for tests)."""
    get_profile_service.cache_clear()
    get_child_bot_service.cache_clear()
    get_footer_service.cache_clear()
    get_discussion_service.cache_clear()
    reset_repository()
