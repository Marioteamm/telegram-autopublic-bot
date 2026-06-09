"""Schema migrations for legacy config.json formats."""
from __future__ import annotations

import logging
from typing import Any

from app.config import (
    ADMIN_ID,
    CHANNEL_ID,
    DEFAULT_PROFILE,
    GROUP_CHAT_ID,
    MAIN_BOT_TOKEN,
    MAX_CHILD_BOTS_PER_USER,
    PROFILE_KEYS,
    SUPER_ADMIN_IDS,
)

logger = logging.getLogger(__name__)


def _profile_user_ids(raw: dict[str, Any]) -> set[str]:
    found: set[str] = set()
    for scope_users in (raw.get("profiles") or {}).values():
        if isinstance(scope_users, dict):
            found |= {str(uid) for uid in scope_users.keys()}
    return found


def migrate_registered_users_split(raw: dict[str, Any]) -> bool:
    """
    Legacy: every bot user was stored in `admins`.
    Split into registered_users (all) and admins (SUPER_ADMIN_IDS only).
    """
    changed = False
    registered = set(str(u) for u in raw.get("registered_users") or [])
    registered |= set(str(a) for a in raw.get("admins") or [])
    registered |= _profile_user_ids(raw)
    new_registered = sorted(registered)
    if raw.get("registered_users") != new_registered:
        raw["registered_users"] = new_registered
        changed = True
    new_admins = sorted(SUPER_ADMIN_IDS)
    if raw.get("admins") != new_admins:
        raw["admins"] = new_admins
        changed = True
    return changed


def migrate_flat_to_v2(raw: dict[str, Any]) -> dict[str, Any]:
    prof = DEFAULT_PROFILE.copy()
    for key in PROFILE_KEYS:
        if key in raw and key not in ("channel_id", "group_chat_id"):
            prof[key] = raw[key]
    if not prof.get("inline_links"):
        url = (raw.get("inline_link_url") or "").strip()
        if url:
            prof["inline_links"] = [
                {"label": (raw.get("inline_link_word") or "Link").strip() or "Link", "url": url}
            ]
    prof["channel_id"] = CHANNEL_ID
    prof["group_chat_id"] = GROUP_CHAT_ID
    admin = str(ADMIN_ID)
    return {
        "admins": sorted(SUPER_ADMIN_IDS),
        "registered_users": [admin],
        "profiles": {admin: prof},
    }


def migrate_child_bots_owner(raw: dict[str, Any]) -> bool:
    old_list = raw.get("child_bot_tokens") or []
    old_tokens = [str(t).strip() for t in old_list if isinstance(t, (str, int)) and str(t).strip()]
    if not old_tokens:
        raw.setdefault("child_bots_by_owner", {})
        return False
    cbo = raw.setdefault("child_bots_by_owner", {})
    if any(isinstance(v, list) and len(v) > 0 for v in cbo.values()):
        return False
    owners = raw.get("registered_users") or raw.get("admins") or []
    owner = str(owners[0]) if owners else str(ADMIN_ID)
    cbo[owner] = [{"token": t, "username": ""} for t in old_tokens]
    raw["child_bot_tokens"] = []
    return True


def normalize_child_bots_owner_keys(raw: dict[str, Any]) -> bool:
    cbo = raw.get("child_bots_by_owner")
    if not isinstance(cbo, dict) or not cbo:
        return False
    merged: dict[str, list] = {}
    changed = False
    for key, value in cbo.items():
        sk = str(key).strip()
        if sk != key:
            changed = True
        if not isinstance(value, list):
            value = []
        if sk in merged:
            changed = True
            seen = {(it.get("token") or "").strip() for it in merged[sk] if isinstance(it, dict)}
            for it in value:
                if isinstance(it, dict):
                    t = (it.get("token") or "").strip()
                    if t and t not in seen:
                        merged[sk].append(it)
                        seen.add(t)
        else:
            merged[sk] = [x for x in value if isinstance(x, dict) and (x.get("token") or "").strip()]
    if merged != cbo:
        changed = True
    raw["child_bots_by_owner"] = merged
    return changed


def tokens_in_child_bots_by_owner(cbo: dict[str, Any]) -> set[str]:
    known: set[str] = set()
    for items in cbo.values():
        if not isinstance(items, list):
            continue
        for it in items:
            if isinstance(it, dict):
                t = (it.get("token") or "").strip()
                if t:
                    known.add(t)
    return known


def merge_orphan_child_bot_tokens(raw: dict[str, Any]) -> bool:
    legacy = raw.get("child_bot_tokens") or []
    want = [str(t).strip() for t in legacy if isinstance(t, (str, int)) and str(t).strip()]
    if not want:
        return False
    cbo = raw.setdefault("child_bots_by_owner", {})
    known = tokens_in_child_bots_by_owner(cbo)
    owners = [str(a) for a in (raw.get("registered_users") or raw.get("admins") or [])]
    if not owners:
        owners = sorted(SUPER_ADMIN_IDS) or [str(ADMIN_ID)]
    changed = False
    for t in want:
        if not t or t == MAIN_BOT_TOKEN or t in known:
            continue
        placed = False
        for oid in owners:
            lst = cbo.setdefault(oid, [])
            if not isinstance(lst, list):
                lst = []
                cbo[oid] = lst
            if len(lst) >= MAX_CHILD_BOTS_PER_USER:
                continue
            lst.append({"token": t, "username": ""})
            known.add(t)
            changed = True
            placed = True
            break
        if not placed:
            logger.warning(
                "Токен %s… у child_bot_tokens не прив’язано до жодного акаунта (ліміт або заповніть registered_users).",
                t[:12],
            )
    if want:
        raw["child_bot_tokens"] = []
    return changed or bool(want)


def migrate_profiles_nested(raw: dict[str, Any]) -> bool:
    prof = raw.get("profiles")
    if not isinstance(prof, dict) or not prof:
        return False
    first = next(iter(prof.keys()))
    if first == "main" or (isinstance(first, str) and first.startswith("child:")):
        return False
    if all(str(k).isdigit() for k in prof.keys()):
        raw["profiles"] = {"main": prof}
        return True
    return False


def migrate_inline_links_from_legacy(profile: dict[str, Any]) -> None:
    if profile.get("inline_links"):
        return
    url = (profile.get("inline_link_url") or "").strip()
    if not url:
        profile["inline_links"] = []
        return
    label = (profile.get("inline_link_word") or "Link").strip() or "Link"
    profile["inline_links"] = [{"label": label, "url": url}]


def normalize_chat_ids(profile: dict[str, Any]) -> None:
    from app.utils.helpers import as_int_id

    for key in ("channel_id", "group_chat_id"):
        n = as_int_id(profile.get(key))
        if n is not None:
            profile[key] = n


def apply_migrations(raw: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    """Run all migrations; return (data, changed)."""
    changed = False
    if "profiles" not in raw:
        raw = migrate_flat_to_v2(raw)
        changed = True
    raw.setdefault("admins", [])
    raw.setdefault("registered_users", [])
    raw.setdefault("profiles", {})
    raw.setdefault("child_bot_tokens", [])
    raw.setdefault("child_bots_by_owner", {})
    for step in (
        normalize_child_bots_owner_keys,
        merge_orphan_child_bot_tokens,
        migrate_profiles_nested,
        migrate_child_bots_owner,
        migrate_registered_users_split,
    ):
        if step(raw):
            changed = True
    raw["profiles"].setdefault("main", {})
    return raw, changed
