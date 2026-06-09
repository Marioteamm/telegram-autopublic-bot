"""Profile and user binding business logic."""
from __future__ import annotations

from typing import Any

from aiogram import Bot

from app.config import DEFAULT_PROFILE, PROFILE_KEYS
from app.storage.migrations import migrate_inline_links_from_legacy, normalize_chat_ids
from app.storage.models import UserProfile
from app.storage.repository import StorageRepository
from app.utils.helpers import as_int_id, scope_key


class ProfileService:
    def __init__(self, repository: StorageRepository) -> None:
        self._repo = repository

    def get_profile(self, user_id: int, bot: Bot) -> dict[str, Any]:
        db = self._repo.read()
        uid = str(user_id)
        sk = scope_key(bot)
        raw = DEFAULT_PROFILE.copy()
        scoped = db.get("profiles", {}).get(sk, {})
        if uid in scoped:
            raw.update(scoped[uid])
        migrate_inline_links_from_legacy(raw)
        normalize_chat_ids(raw)
        return UserProfile.from_dict(raw).to_dict()

    def save_profile(self, user_id: int, data: dict[str, Any], bot: Bot) -> None:
        uid = str(user_id)
        sk = scope_key(bot)
        patch = {key: data[key] for key in PROFILE_KEYS if key in data}

        def mutator(db: dict[str, Any]) -> None:
            scoped = db.setdefault("profiles", {}).setdefault(sk, {})
            current = DEFAULT_PROFILE.copy()
            if uid in scoped:
                current.update(scoped[uid])
            migrate_inline_links_from_legacy(current)
            normalize_chat_ids(current)
            current.update(patch)
            merged = UserProfile.from_dict(current).to_dict()
            normalize_chat_ids(merged)
            scoped[uid] = {key: merged[key] for key in PROFILE_KEYS}

        self._repo.update(mutator)

    def ensure_user_registered(self, user_id: int, bot: Bot) -> None:
        s = str(user_id)
        sk = scope_key(bot)
        db = self._repo.read()
        if s in db.get("registered_users", []) and s in db.get("profiles", {}).get(sk, {}):
            return

        def mutator(db: dict[str, Any]) -> None:
            registered = db.setdefault("registered_users", [])
            if s not in registered:
                registered.append(s)
            scoped = db.setdefault("profiles", {}).setdefault(sk, {})
            if s not in scoped:
                scoped[s] = DEFAULT_PROFILE.copy()

        self._repo.update(mutator)

    def is_registered(self, user_id: int) -> bool:
        return str(user_id) in self._repo.read().get("registered_users", [])

    def is_admin(self, user_id: int) -> bool:
        """Super-admin (server owner), not a regular bot user."""
        return str(user_id) in self._repo.read().get("admins", [])

    def find_user_by_channel(self, channel_id: int, bot: Bot) -> int | None:
        want = as_int_id(channel_id)
        if want is None:
            return None
        db = self._repo.read()
        sk = scope_key(bot)
        for uid, prof in db.get("profiles", {}).get(sk, {}).items():
            if as_int_id(prof.get("channel_id")) == want:
                return int(uid)
        return None

    def find_user_by_group_and_channel(
        self, group_id: int, sender_channel_id: int, bot: Bot
    ) -> int | None:
        gid = as_int_id(group_id)
        sid = as_int_id(sender_channel_id)
        if gid is None or sid is None:
            return None
        db = self._repo.read()
        sk = scope_key(bot)
        for uid, prof in db.get("profiles", {}).get(sk, {}).items():
            if as_int_id(prof.get("group_chat_id")) == gid and as_int_id(prof.get("channel_id")) == sid:
                return int(uid)
        return None

    def channel_taken(self, channel_id: int, except_user_id: int, bot: Bot) -> bool:
        owner = self.find_user_by_channel(channel_id, bot)
        return owner is not None and owner != except_user_id

    def group_taken(self, group_id: int, except_user_id: int, bot: Bot) -> bool:
        gid = as_int_id(group_id)
        if gid is None:
            return False
        db = self._repo.read()
        sk = scope_key(bot)
        for uid, prof in db.get("profiles", {}).get(sk, {}).items():
            if int(uid) != except_user_id and as_int_id(prof.get("group_chat_id")) == gid:
                return True
        return False

    @staticmethod
    def automation_paused(config: dict[str, Any]) -> bool:
        return bool(config.get("paused"))

    @staticmethod
    def mode_label(mode: str) -> str:
        labels = {
            "discussion": "лише чат обговорень",
            "channel": "лише допис у пості каналу",
            "both": "і чат, і допис у каналі",
        }
        return labels.get(mode, mode)

    @staticmethod
    def bind_status_plain(config: dict[str, Any]) -> str:
        ch = as_int_id(config.get("channel_id"))
        gr = as_int_id(config.get("group_chat_id"))
        ch_ok = ch is not None
        gr_ok = gr is not None
        ch_line = (
            f"📢 Канал: ✅ прив’язано ({ch})"
            if ch_ok
            else "📢 Канал: ❌ не вказано — «Прив’язка» або перешліть пост з каналу"
        )
        gr_line = (
            f"💬 Чат обговорень: ✅ прив’язано ({gr})"
            if gr_ok
            else "💬 Чат обговорень: ❌ не вказано — «Прив’язка»"
        )
        if ch_ok and gr_ok:
            hint = "\n↳ Обидва ✅ — можна повний режим «Обидва»."
        elif ch_ok and not gr_ok:
            hint = "\n↳ Лише канал — допис у пості; додайте чат для відповідей у групі."
        elif not ch_ok and gr_ok:
            hint = "\n↳ Лише чат — відповіді в групі; додайте канал для допису в пості."
        else:
            hint = "\n↳ Вкажіть канал і/або чат."
        return f"Стан прив’язки\n{ch_line}\n{gr_line}{hint}"
