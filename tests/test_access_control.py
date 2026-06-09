"""Cross-user binding isolation."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from aiogram import Bot

from app.container import reset_container
from app.services.profile_service import ProfileService
from app.storage.json_repository import JsonStorageRepository
from tests.constants import FAKE_BOT_TOKEN


@pytest.fixture
def profile_service(tmp_path: Path) -> ProfileService:
    reset_container()
    db_path = tmp_path / "config.json"
    db_path.write_text(
        json.dumps(
            {
                "admins": ["111111111"],
                "registered_users": ["100", "200"],
                "profiles": {
                    "main": {
                        "100": {
                            "channel_id": -100111,
                            "group_chat_id": None,
                            "text": "a",
                            "gif_url": "",
                            "button_text": "b",
                            "button_url": "https://t.me/a",
                            "post_mode": "both",
                            "channel_footer_text": "",
                            "inline_links": [],
                            "paused": False,
                        }
                    }
                },
                "child_bots_by_owner": {},
                "child_bot_tokens": [],
            }
        ),
        encoding="utf-8",
    )
    return ProfileService(JsonStorageRepository(str(db_path)))


def test_channel_taken_for_other_user(profile_service: ProfileService) -> None:
    bot = Bot(token=FAKE_BOT_TOKEN)
    assert profile_service.channel_taken(-100111, except_user_id=100, bot=bot) is False
    assert profile_service.channel_taken(-100111, except_user_id=200, bot=bot) is True
    assert profile_service.find_user_by_channel(-100111, bot) == 100
