"""Storage abstraction — swap JSON for SQLite without changing services."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Any


class StorageRepository(ABC):
    """Persistence contract used by profile and child-bot services."""

    @abstractmethod
    def read(self) -> dict[str, Any]:
        """Return full database document (legacy dict shape)."""

    @abstractmethod
    def write(self, data: dict[str, Any]) -> None:
        """Persist full database document."""

    def update(self, mutator: Callable[[dict[str, Any]], None]) -> None:
        """Read-modify-write with optional locking in concrete implementations."""
        data = self.read()
        mutator(data)
        self.write(data)
