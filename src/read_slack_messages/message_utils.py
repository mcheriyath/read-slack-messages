from __future__ import annotations

import re
from collections.abc import Mapping

MENTION_RE = re.compile(r"<@[^>]+>")


def should_handle_event(event: Mapping[str, object], own_user_id: str | None) -> bool:
    event_type = event.get("type")
    channel_type = event.get("channel_type")
    subtype = event.get("subtype")
    user = event.get("user")
    if subtype is not None:
        return False
    if event.get("bot_id") is not None:
        return False
    if own_user_id and user == own_user_id:
        return False
    if event_type == "app_mention":
        return True
    return event_type == "message" and channel_type in {"im", "app_home"}


def normalize_event_text(text: str, own_user_id: str | None) -> str:
    normalized = text
    if own_user_id:
        normalized = normalized.replace(f"<@{own_user_id}>", " ")
    normalized = MENTION_RE.sub(" ", normalized)
    return " ".join(normalized.split())
