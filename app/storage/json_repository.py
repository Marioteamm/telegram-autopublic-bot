"""JSON file storage (current production backend)."""
from __future__ import annotations

import json
import os
import threading
from typing import Any

from app.storage.migrations import apply_migrations
from app.storage.repository import StorageRepository
from app.config import SUPER_ADMIN_IDS
from app.utils.logger import get_logger

logger = get_logger(__name__)


class JsonStorageRepository(StorageRepository):
    def __init__(self, path: str) -> None:
        self._path = path
        self._lock = threading.RLock()

    def _empty(self) -> dict[str, Any]:
        return {
            "admins": sorted(SUPER_ADMIN_IDS),
            "registered_users": [],
            "profiles": {"main": {}},
            "child_bots_by_owner": {},
            "child_bot_tokens": [],
        }

    def read(self) -> dict[str, Any]:
        with self._lock:
            if not os.path.exists(self._path):
                return self._empty()
            with open(self._path, encoding="utf-8") as fh:
                raw = json.load(fh)
            migrated, changed = apply_migrations(raw)
            if changed:
                self._write_unlocked(migrated)
            return migrated

    def write(self, data: dict[str, Any]) -> None:
        with self._lock:
            self._write_unlocked(data)

    def update(self, mutator) -> None:
        with self._lock:
            if not os.path.exists(self._path):
                data = self._empty()
            else:
                with open(self._path, encoding="utf-8") as fh:
                    data = json.load(fh)
            data, _ = apply_migrations(data)
            mutator(data)
            self._write_unlocked(data)

    def _write_unlocked(self, data: dict[str, Any]) -> None:
        with open(self._path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        logger.debug("Saved database to %s", self._path)
