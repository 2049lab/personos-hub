"""Read only the authenticated user's top-level Memos notes outside spaces."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import re
import unicodedata

NAME = "memos"
WINDOW = timedelta(days=14)
PAGE_SIZE = 50
MAX_PAGES = 8


def owner_name(get) -> str:
    reply = get("/api/auth/me", {})
    user = reply.get("user") if isinstance(reply, dict) else None
    if not isinstance(user, dict) or user.get("state") != "NORMAL":
        raise ValueError("Active Memos user required.")
    # The current API uses usernames, including legacy email-like names.
    name = user.get("name")
    if (not isinstance(name, str) or not re.fullmatch(r"users/[a-zA-Z0-9_@.+-]{1,254}", name)
            or name != "users/" + str(user.get("username", ""))):
        raise ValueError("Invalid Memos user identity.")
    return name


def note(item: dict, owner: str, start: datetime, end: datetime) -> dict | None:
    if not isinstance(item, dict) or not isinstance(item.get("creator"), str):
        raise ValueError("Missing Memos author.")
    if (item["creator"] != owner or item.get("state") != "NORMAL"
            or item.get("visibility") not in {"PRIVATE", "PUBLIC", "PROTECTED"}
            or item.get("parent") not in (None, "") or item.get("space") not in (None, "")):
        return None
    name = item.get("name")
    if not isinstance(name, str) or not re.fullmatch(r"memos/[a-zA-Z0-9_-]{1,128}", name):
        raise ValueError("Missing stable memo identity.")
    if not isinstance(item.get("updateTime"), str):
        raise ValueError("Missing memo update time.")
    updated = datetime.fromisoformat(item["updateTime"])
    if updated.tzinfo is None:
        raise ValueError("Missing memo time zone.")
    if not start <= updated <= end:
        return None
    content = item.get("content")
    if not isinstance(content, str) or "\0" in content:
        raise ValueError("Invalid memo body.")
    content = content.strip()
    if not content:
        return None
    heading = content.split("\n", 1)[0].lstrip("# ").strip()
    heading = "".join(c if unicodedata.category(c) not in {"Cc", "Cf"} else " " for c in heading)
    title = " ".join(heading.split())[:96] or "Memos"
    return dict(id=name, title=title, text=content, timestamp=updated.astimezone(timezone.utc).isoformat())


def read(get, scope: str, now: datetime) -> tuple[str, list[dict]]:
    if scope or now.tzinfo is None:
        raise ValueError("Use the Memos instance URL and a timezone-aware clock.")
    owner = owner_name(get)
    start = now - WINDOW
    # Fix both bounds across all requests to avoid a moving pagination window.
    query = {
        "pageSize": PAGE_SIZE,
        "state": "NORMAL",
        "orderBy": "update_time desc, name asc",
        "filter": (f'creator == "{owner}" && parent == null && space == null'
                   f' && updated_ts >= timestamp({int(start.timestamp())})'
                   f' && updated_ts <= timestamp({int(now.timestamp())})'),
    }
    records = {}
    cursors = set()
    for _ in range(MAX_PAGES):
        result = get("/api/memos", query)
        items = result.get("memos") if isinstance(result, dict) else None
        if not isinstance(items, list) or len(items) > PAGE_SIZE:
            raise ValueError("Invalid Memos page.")
        for item in items:
            row = note(item, owner, start, now)
            if row and records.setdefault(row["id"], row) != row:
                raise ValueError("Memo changed during pagination.")
        cursor = result.get("nextPageToken", "")
        if cursor == "":
            break
        if (not isinstance(cursor, str) or len(cursor) > 1024 or not cursor.isprintable()
                or not cursor.strip() or cursor in cursors):
            raise ValueError("Invalid Memos page token.")
        cursors.add(cursor)
        query = dict(query, pageToken=cursor)
    else:
        raise ValueError("Memos page limit exceeded.")
    if owner_name(get) != owner:
        raise ValueError("Memos account changed.")
    return owner, sorted(records.values(), key=lambda row: (row["timestamp"], row["id"]))
