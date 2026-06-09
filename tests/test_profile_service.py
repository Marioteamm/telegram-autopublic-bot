"""ProfileService registration and access control."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from aiogram import Bot

from app.config import SUPER_ADMIN_IDS
from app.container import reset_container
from app.services.profile_service import ProfileService
from app.storage.json_repository import JsonStorageRepository
from tests.constants import FAKE_BOT_TOKEN


@pytest.fixture
def profile_service(tmp_path: Path) -> ProfileService:
    reset_container()
    db_path = tmp_path / "test_config.json"
    db_path.write_text(
        json.dumps(
            {
                "admins": sorted(SUPER_ADMIN_IDS),
                "registered_users": [],
                "profiles": {"main": {}},
                "child_bots_by_owner": {},
                "child_bot_tokens": [],
            }
        ),
        encoding="utf-8",
    )
    repo = JsonStorageRepository(str(db_path))
    return ProfileService(repo)


@pytest.fixture
def bot() -> Bot:
    return Bot(token=FAKE_BOT_TOKEN)


def test_ensure_user_registered_adds_registered_not_admin(
    profile_service: ProfileService, bot: Bot
) -> None:
    user_id = 42_424_242
    profile_service.ensure_user_registered(user_id, bot)
    db = profile_service._repo.read()
    assert str(user_id) in db["registered_users"]
    assert str(user_id) not in db["admins"]
    assert str(user_id) in db["profiles"]["main"]


def test_regular_user_is_not_admin(profile_service: ProfileService, bot: Bot) -> None:
    user_id = 99_999_999
    profile_service.ensure_user_registered(user_id, bot)
    assert profile_service.is_registered(user_id)
    assert not profile_service.is_admin(user_id)


def test_super_admin_from_env_is_admin(profile_service: ProfileService) -> None:
    super_id = int(next(iter(SUPER_ADMIN_IDS)))
    assert profile_service.is_admin(super_id)


def test_save_profile_merges_inside_update(profile_service: ProfileService, bot: Bot) -> None:
    user_id = 1_111_111
    profile_service.ensure_user_registered(user_id, bot)
    profile_service.save_profile(user_id, {"text": "hello", "button_text": "Go"}, bot)
    profile = profile_service.get_profile(user_id, bot)
    assert profile["text"] == "hello"
    assert profile["button_text"] == "Go"
    assert profile["button_url"] == "https://t.me/your_channel"
