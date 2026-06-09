"""Database factory and shared repository instance."""
from __future__ import annotations

import os

from app.config import CONFIG_FILE
from app.storage.json_repository import JsonStorageRepository
from app.storage.repository import StorageRepository
from app.storage.sqlite_repository import SqliteStorageRepository

_repo: StorageRepository | None = None


def get_repository() -> StorageRepository:
    global _repo
    if _repo is None:
        backend = os.environ.get("STORAGE_BACKEND", "json").lower()
        if backend == "sqlite":
            db_path = os.environ.get("SQLITE_PATH", "bot.db")
            _repo = SqliteStorageRepository(db_path)
        else:
            _repo = JsonStorageRepository(CONFIG_FILE)
    return _repo


def reset_repository() -> None:
    """For tests — clear cached singleton."""
    global _repo
    _repo = None
