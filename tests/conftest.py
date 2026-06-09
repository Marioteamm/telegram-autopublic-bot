"""Pytest configuration."""
from __future__ import annotations

import os

from tests.constants import FAKE_BOT_TOKEN

os.environ.setdefault("BOT_TOKEN", FAKE_BOT_TOKEN)
os.environ.setdefault("SUPER_ADMIN_IDS", "111111111")
