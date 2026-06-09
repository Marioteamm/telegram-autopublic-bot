"""Domain models for profiles and child bots."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

from app.config import DEFAULT_PROFILE, PROFILE_KEYS

PostMode = Literal["discussion", "channel", "both"]


@dataclass
class InlineLink:
    label: str
    url: str

    def to_dict(self) -> dict[str, str]:
        return {"label": self.label, "url": self.url}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> InlineLink | None:
        label = (data.get("label") or "").strip()
        url = (data.get("url") or "").strip()
        if not label or not url:
            return None
        return cls(label=label, url=url)


@dataclass
class UserProfile:
    channel_id: int | None = None
    group_chat_id: int | None = None
    text: str = DEFAULT_PROFILE["text"]
    gif_url: str = ""
    button_text: str = DEFAULT_PROFILE["button_text"]
    button_url: str = DEFAULT_PROFILE["button_url"]
    post_mode: PostMode = "both"
    channel_footer_text: str = ""
    inline_links: list[InlineLink] = field(default_factory=list)
    paused: bool = False

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["inline_links"] = [link.to_dict() for link in self.inline_links]
        return data

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> UserProfile:
        links: list[InlineLink] = []
        for item in raw.get("inline_links") or []:
            if isinstance(item, dict):
                link = InlineLink.from_dict(item)
                if link:
                    links.append(link)
        kwargs = {k: raw[k] for k in PROFILE_KEYS if k in raw and k != "inline_links"}
        profile = cls(**kwargs)  # type: ignore[arg-type]
        profile.inline_links = links
        return profile


@dataclass
class ChildBotRecord:
    token: str
    username: str = ""

    def to_dict(self) -> dict[str, str]:
        return {"token": self.token, "username": self.username}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ChildBotRecord | None:
        token = (data.get("token") or "").strip()
        if not token:
            return None
        return cls(token=token, username=(data.get("username") or "").strip())
