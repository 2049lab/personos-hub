"""Collect only the authenticated listener's recent book and podcast playback sessions."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
import re
import unicodedata

NAME = "audiobookshelf"
WINDOW = timedelta(days=30)
PAGE_SIZE = 50
MAX_PAGES = 3


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", value):
        raise ValueError("Missing playback or account identity.")
    return value


def listener(get):
    me = get("/api/me")
    if (not isinstance(me, dict) or me.get("isActive") is not True or me.get("isLocked") is not False
            or me.get("type") == "guest"):
        raise ValueError("An active personal account is required.")
    return identifier(me.get("id"))


def title(value):
    if not isinstance(value, str) or "://" in value or value.lstrip().startswith(("/", "\\")):
        return ""
    text = "".join(" " if unicodedata.category(c) in ("Cc", "Cf") else c for c in value)
    return " ".join(text.split()).encode()[:512].decode(errors="ignore").strip()


def session_title(item):
    display = title(item.get("displayTitle"))
    metadata = item.get("mediaMetadata")
    series = title(metadata.get("title")) if isinstance(metadata, dict) else ""
    if item["mediaType"] == "podcast" and series and display and series != display:
        return title(series + " · " + display)
    return display or series


def instant(milliseconds):
    if type(milliseconds) is not int or milliseconds <= 0:
        raise ValueError("Missing playback time.")
    return datetime.fromtimestamp(milliseconds // 1000, timezone.utc)


def session(item, owner, start, end):
    if not isinstance(item, dict) or item.get("userId") != owner:
        raise ValueError("Playback session does not belong to the current listener.")
    key = identifier(item.get("id"))
    started = instant(item.get("startedAt"))
    if not start <= started <= end or item.get("mediaType") not in ("book", "podcast"):
        return None
    # timeListening is elapsed listening in seconds. duration and currentTime describe the media.
    raw = item.get("timeListening")
    if type(raw) not in (int, float, str) or not re.fullmatch(r"[0-9]{1,10}(?:\.[0-9]{1,18})?", str(raw)):
        raise ValueError("Invalid listening time.")
    seconds = Decimal(str(raw))
    name = session_title(item)
    if not seconds or not name:
        return None
    kind = "Podcast" if item["mediaType"] == "podcast" else "Audiobook"
    unit = "second" if seconds == 1 else "seconds"
    text = f"{kind} · {name}\nListening time: {seconds.normalize():f} {unit}"
    return dict(id=key, title=name, text=text, timestamp=started.isoformat())


def read(get, scope: str, now: datetime) -> tuple[str, list[dict]]:
    if scope or now.tzinfo is None:
        raise ValueError("Use a bare instance URL and a timezone-aware clock.")
    owner = listener(get)
    start = now - WINDOW
    total = None
    seen = set()
    rows = []
    for page in range(MAX_PAGES):
        result = get("/api/me/listening-sessions", {"itemsPerPage": PAGE_SIZE, "page": page})
        if not isinstance(result, dict) or not all(
                type(result.get(key)) is int for key in ("total", "numPages", "page", "itemsPerPage")):
            raise ValueError("Invalid session pagination.")
        if total is None:
            total = result["total"]
        pages = (total + PAGE_SIZE - 1) // PAGE_SIZE
        sessions = result.get("sessions")
        if (total < 0 or result["total"] != total or result["numPages"] != pages
                or result["page"] != page or result["itemsPerPage"] != PAGE_SIZE
                or not isinstance(sessions, list) or len(sessions) != min(PAGE_SIZE, total - page * PAGE_SIZE)):
            raise ValueError("Incomplete or changing session page.")
        older = True
        for item in sessions:
            row = session(item, owner, start, now)
            if item["id"] in seen:
                raise ValueError("Session moved while paging.")
            seen.add(item["id"])
            if row:
                rows.append(row)
            if instant(item.get("updatedAt")) >= start:
                older = False
        # The server orders playback history by most recent update, not by start time.
        if page + 1 >= pages or older:
            break
    if listener(get) != owner:
        raise ValueError("Listener changed during collection.")
    return owner, sorted(rows, key=lambda row: (row["timestamp"], row["id"]))
