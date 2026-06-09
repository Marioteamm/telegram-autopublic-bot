"""SQLite backend stub — schema ready for future migration from JSON."""
from __future__ import annotations

from typing import Any

from app.storage.repository import StorageRepository

SCHEMA = """
-- Future SQLite schema (not yet wired as default backend)
CREATE TABLE IF NOT EXISTS admins (
    user_id TEXT PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS profiles (
    scope_key TEXT NOT NULL,
    user_id TEXT NOT NULL,
    data_json TEXT NOT NULL,
    PRIMARY KEY (scope_key, user_id)
);

CREATE TABLE IF NOT EXISTS child_bots (
    owner_user_id TEXT NOT NULL,
    token TEXT NOT NULL UNIQUE,
    username TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (owner_user_id, token)
);
"""


class SqliteStorageRepository(StorageRepository):
    """
    Placeholder for SQLite migration.

    To migrate:
    1. Read JSON via JsonStorageRepository.read()
    2. Import rows into tables defined in SCHEMA
    3. Set STORAGE_BACKEND=sqlite in environment
    """

    def __init__(self, path: str) -> None:
        self._path = path
        raise NotImplementedError(
            "SQLite backend is prepared but not implemented. "
            "Use JsonStorageRepository or implement import from config.json first."
        )

    def read(self) -> dict[str, Any]:
        raise NotImplementedError

    def write(self, data: dict[str, Any]) -> None:
        raise NotImplementedError
