"""Input validation and parsing."""
from __future__ import annotations

from typing import Any


def is_valid_url(url: str) -> bool:
    return url.startswith(("http://", "https://", "tg://"))


def parse_inline_links_bulk(text: str) -> list[dict[str, str]]:
    """Lines: «Label | URL». Label may contain spaces."""
    out: list[dict[str, str]] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "|" not in line:
            continue
        left, right = line.split("|", 1)
        label = left.strip()
        url = right.strip()
        if not is_valid_url(url):
            continue
        if not label:
            label = "link"
        out.append({"label": label, "url": url})
    return out
