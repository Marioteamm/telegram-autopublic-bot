"""Repository atomic updates and legacy migration."""
from __future__ import annotations

import json
import threading
from pathlib import Path

import pytest

from app.config import SUPER_ADMIN_IDS
from app.storage.json_repository import JsonStorageRepository


@pytest.fixture
def repo(tmp_path: Path) -> JsonStorageRepository:
    path = tmp_path / "config.json"
    path.write_text(
        json.dumps(
            {
                "admins": ["6774041533", "7918853420", "5867458121"],
                "profiles": {"main": {"6774041533": {"text": "a", "post_mode": "both"}}},
                "child_bots_by_owner": {},
                "child_bot_tokens": [],
            }
        ),
        encoding="utf-8",
    )
    return JsonStorageRepository(str(path))


def test_migrate_legacy_admins_to_registered_users(repo: JsonStorageRepository) -> None:
    data = repo.read()
    assert "registered_users" in data
    assert set(data["registered_users"]) >= {"6774041533", "7918853420", "5867458121"}
    assert set(data["admins"]) == set(SUPER_ADMIN_IDS)


def test_concurrent_update_preserves_both_users(repo: JsonStorageRepository) -> None:
    errors: list[Exception] = []

    def writer(uid: str, text: str) -> None:
        try:
            def mutator(db: dict) -> None:
                db.setdefault("profiles", {}).setdefault("main", {})[uid] = {
                    "channel_id": None,
                    "group_chat_id": None,
                    "text": text,
                    "gif_url": "",
                    "button_text": "x",
                    "button_url": "https://t.me/x",
                    "post_mode": "both",
                    "channel_footer_text": "",
                    "inline_links": [],
                    "paused": False,
                }

            repo.update(mutator)
        except Exception as exc:
            errors.append(exc)

    threads = [
        threading.Thread(target=writer, args=("100", "one")),
        threading.Thread(target=writer, args=("200", "two")),
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors
    data = repo.read()
    assert data["profiles"]["main"]["100"]["text"] == "one"
    assert data["profiles"]["main"]["200"]["text"] == "two"
