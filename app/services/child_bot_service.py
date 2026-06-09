"""Child bot registration, polling, and Telegram sync."""
from __future__ import annotations

import asyncio
import html
from dataclasses import dataclass
from typing import Any

from aiogram import Bot, Dispatcher

from app.config import (
    BOTFATHER_TOKEN_RE,
    CHILD_BOTS_SYNC_INTERVAL_SEC,
    MAIN_BOT_TOKEN,
    MAX_CHILD_BOTS_PER_USER,
)
from app.storage.models import ChildBotRecord
from app.storage.repository import StorageRepository
from app.utils.helpers import child_scope_key_for_token, token_key
from app.utils.logger import get_logger

logger = get_logger(__name__)

ALLOWED_UPDATES = [
    "message",
    "edited_message",
    "callback_query",
    "channel_post",
    "my_chat_member",
]


@dataclass
class _SyncResult:
    token: str
    username: str | None = None
    remove: bool = False


class ChildBotService:
    def __init__(self, repository: StorageRepository) -> None:
        self._repo = repository
        self._poll_tasks: dict[str, asyncio.Task] = {}
        self._dispatcher: Dispatcher | None = None

    def set_dispatcher(self, dispatcher: Dispatcher) -> None:
        self._dispatcher = dispatcher

    def all_tokens(self) -> list[str]:
        return self._all_registered_child_tokens(self._repo.read())

    def get_owned(self, user_id: int) -> list[dict[str, str]]:
        return [r.to_dict() for r in self._build_owned_list(self._repo.read(), user_id)]

    def summary_html(self, user_id: int) -> str:
        items = self.get_owned(user_id)
        n = len(items)
        cap = MAX_CHILD_BOTS_PER_USER
        lines: list[str] = [f"<b>Ваші боти на сервері:</b> {n}/{cap}"]
        if not items:
            lines.append(
                "Дочірніх ботів ще немає — натисніть <b>«🤖 Зробити свого бота»</b> (лиміт "
                f"{cap} на акаунт)."
            )
        else:
            for it in items:
                un = (it.get("username") or "").strip()
                if un and not un.startswith("@"):
                    un = "@" + un
                label = html.escape(un) if un else "<i>(ім’я не збережено)</i>"
                lines.append(f"• {label}")
            if n < cap:
                lines.append(f"• Можна додати ще <b>{cap - n}</b> бота.")
        return "\n".join(lines)

    def summary_plain(self, user_id: int) -> str:
        items = self.get_owned(user_id)
        n = len(items)
        cap = MAX_CHILD_BOTS_PER_USER
        lines = [f"Ваші боти на сервері: {n}/{cap}"]
        if not items:
            lines.append(f"Дочірніх ботів немає — «Зробити свого бота» (макс. {cap}).")
        else:
            for it in items:
                un = (it.get("username") or "").strip()
                if un and not un.startswith("@"):
                    un = "@" + un
                lines.append(f"• {un if un else '(без @ у базі)'}")
            if n < cap:
                lines.append(f"Можна додати ще {cap - n}.")
        return "\n".join(lines) + "\n\n"

    def add_token(
        self, token: str, owner_user_id: int, username: str | None = None
    ) -> tuple[bool, str]:
        token = token.strip()
        if not BOTFATHER_TOKEN_RE.match(token):
            return (
                False,
                "Невірний формат токену. Потрібен рядок від @BotFather на кшталт "
                "<code>your_bot_id:your_secret</code>",
            )
        if token == MAIN_BOT_TOKEN:
            return False, "Це токен основного бота — його не додають окремо."
        db = self._repo.read()
        if token in self._all_registered_child_tokens(db):
            return False, "Цей токен уже підключено до сервера (ваш або чужий запис)."
        if len(self._build_owned_list(db, owner_user_id)) >= MAX_CHILD_BOTS_PER_USER:
            return (
                False,
                f"Ліміт: не більше <b>{MAX_CHILD_BOTS_PER_USER}</b> дочірніх ботів на один Telegram-акаунт "
                "(уже є підключені боти або профіль у дочірньому боті).",
            )
        owner_key = str(owner_user_id)
        un = (username or "").strip()
        if un and not un.startswith("@"):
            un = "@" + un

        def mutator(data: dict[str, Any]) -> None:
            data.setdefault("child_bots_by_owner", {}).setdefault(owner_key, []).append(
                ChildBotRecord(token=token, username=un).to_dict()
            )

        self._repo.update(mutator)
        return True, "OK"

    def remove_by_index(self, owner_user_id: int, index: int) -> tuple[bool, str]:
        db = self._repo.read()
        merged = self._build_owned_list(db, owner_user_id)
        if index < 0 or index >= len(merged):
            return False, "Невірний номер бота — оновіть меню (/start)."
        token = token_key(merged[index].token)
        if not token:
            return False, "У записі немає токену."

        def mutator(data: dict[str, Any]) -> None:
            self._purge_token(data, token)

        self._repo.update(mutator)
        self.cancel_poll(token)
        return True, "purged"

    def schedule_poll(self, token: str) -> asyncio.Task | None:
        t = token_key(token)
        if t in self._poll_tasks and not self._poll_tasks[t].done():
            return self._poll_tasks[t]
        task = asyncio.create_task(self._poll_one(t))
        self._poll_tasks[t] = task
        return task

    def cancel_poll(self, token: str) -> None:
        t = token_key(token)
        task = self._poll_tasks.pop(t, None)
        if task and not task.done():
            task.cancel()

    async def sync_with_telegram(self) -> None:
        db = self._repo.read()
        tokens = self._all_registered_child_tokens(db)
        if not tokens:
            return

        results: list[_SyncResult] = []
        for token in tokens:
            if not token or token == MAIN_BOT_TOKEN:
                continue
            bot = Bot(token=token)
            try:
                me = await bot.get_me()
                un = (me.username or "").strip()
                if un and not un.startswith("@"):
                    un = "@" + un
                results.append(_SyncResult(token=token, username=un))
            except Exception as exc:
                logger.warning(
                    "Дочірній бот не відповідає (видаляю з бази): %s… %s",
                    token[:12],
                    exc,
                )
                results.append(_SyncResult(token=token, remove=True))
                self.cancel_poll(token)
            finally:
                await bot.session.close()

        by_token = {r.token: r for r in results}

        def mutator(data: dict[str, Any]) -> None:
            for token, result in by_token.items():
                if result.remove:
                    self._purge_token(data, token)
                    continue
                for items in (data.get("child_bots_by_owner") or {}).values():
                    if not isinstance(items, list):
                        continue
                    for it in items:
                        if isinstance(it, dict) and token_key(it.get("token") or "") == token:
                            it["username"] = result.username or ""

        self._repo.update(mutator)
        cbo = self._repo.read().get("child_bots_by_owner") or {}
        n_tokens = sum(len(v) for v in cbo.values() if isinstance(v, list))
        logger.info("Синхронізація дочірніх ботів: у базі залишилось %s токен(ів).", n_tokens)

    async def periodic_sync(self) -> None:
        next_delay = 60.0
        while True:
            try:
                await asyncio.sleep(next_delay)
            except asyncio.CancelledError:
                logger.debug("Синхронізацію дочірніх ботів зупинено.")
                return
            next_delay = float(CHILD_BOTS_SYNC_INTERVAL_SEC)
            try:
                await self.sync_with_telegram()
            except asyncio.CancelledError:
                logger.debug("Синхронізацію дочірніх ботів зупинено.")
                return
            except Exception:
                logger.exception("periodic child bots sync")

    async def _poll_one(self, token: str) -> None:
        if self._dispatcher is None:
            logger.error("Dispatcher not set for child bot polling")
            return
        token = token_key(token)
        bot = Bot(token=token)
        try:
            me = await bot.get_me()
            logger.info("Дочірній бот (long poll → feed_update): @%s (id=%s)", me.username, me.id)
            await bot.delete_webhook(drop_pending_updates=True)
            offset: int | None = None
            while True:
                updates = await bot.get_updates(
                    offset=offset,
                    timeout=50,
                    allowed_updates=ALLOWED_UPDATES,
                )
                for upd in updates:
                    offset = upd.update_id + 1
                    await self._dispatcher.feed_update(bot, upd)
        except asyncio.CancelledError:
            logger.debug("Polling дочірнього бота зупинено (%s…).", token[:12])
            return
        except Exception as exc:
            logger.exception("Дочірній бот (%s…): %s", token[:16], exc)
        finally:
            await bot.session.close()

    def _all_registered_child_tokens(self, db: dict[str, Any]) -> list[str]:
        out: list[str] = []
        cbo = db.get("child_bots_by_owner") or {}
        for items in cbo.values():
            if not isinstance(items, list):
                continue
            for it in items:
                if isinstance(it, dict):
                    t = (it.get("token") or "").strip()
                else:
                    t = str(it).strip()
                if t and t != MAIN_BOT_TOKEN and t not in out:
                    out.append(t)
        for t in db.get("child_bot_tokens") or []:
            s = str(t).strip()
            if s and s != MAIN_BOT_TOKEN and s not in out:
                out.append(s)
        return out

    def _token_matching_prefix(self, db: dict[str, Any], prefix: str) -> str | None:
        p = str(prefix).strip()
        for t in self._all_registered_child_tokens(db):
            if t.split(":", 1)[0] == p:
                return t
        return None

    def _username_for_token(self, db: dict[str, Any], token: str) -> str:
        for items in (db.get("child_bots_by_owner") or {}).values():
            if not isinstance(items, list):
                continue
            for it in items:
                if isinstance(it, dict) and (it.get("token") or "").strip() == token:
                    return (it.get("username") or "").strip()
        return ""

    def _build_owned_list(self, db: dict[str, Any], user_id: int) -> list[ChildBotRecord]:
        uid = str(user_id)
        cbo = db.get("child_bots_by_owner") or {}
        raw = cbo.get(uid, [])
        if not isinstance(raw, list):
            raw = []
        items: list[ChildBotRecord] = []
        seen: set[str] = set()
        for x in raw:
            if not isinstance(x, dict):
                continue
            rec = ChildBotRecord.from_dict(x)
            if not rec or rec.token in seen:
                continue
            items.append(rec)
            seen.add(rec.token)
        profiles = db.get("profiles") or {}
        for sk, scope_users in profiles.items():
            if not isinstance(sk, str) or not sk.startswith("child:"):
                continue
            if not isinstance(scope_users, dict) or uid not in scope_users:
                continue
            prefix = sk.split(":", 1)[1]
            tok = self._token_matching_prefix(db, prefix)
            if not tok or tok in seen:
                continue
            un = self._username_for_token(db, tok)
            items.append(ChildBotRecord(token=tok, username=un))
            seen.add(tok)
        return items

    @staticmethod
    def _purge_token(db: dict[str, Any], token: str) -> None:
        t = token_key(token)
        if not t:
            return
        cbo = db.setdefault("child_bots_by_owner", {})
        for oid, items in list(cbo.items()):
            if not isinstance(items, list):
                continue
            filt = [
                it
                for it in items
                if not (isinstance(it, dict) and token_key(it.get("token") or "") == t)
            ]
            if len(filt) != len(items):
                cbo[oid] = filt
        leg = db.get("child_bot_tokens") or []
        db["child_bot_tokens"] = [x for x in leg if token_key(str(x)) != t]
        sk = child_scope_key_for_token(t)
        db.setdefault("profiles", {}).pop(sk, None)

    def get_owned_entry(self, user_id: int, index: int) -> dict[str, str] | None:
        merged = self._build_owned_list(self._repo.read(), user_id)
        if index < 0 or index >= len(merged):
            return None
        return merged[index].to_dict()
