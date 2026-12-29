"""Sync the two owner-only bookmark lists. Never follow URLs in linkding responses."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import re
from urllib.parse import urlsplit

NAME = "linkding"
LIMIT = 100
PAGES = 3


def require(condition):
    if not condition:
        raise ValueError("Check the account label or linkding response.")


def bookmarks(get, archived, since):
    path = "/api/bookmarks/archived/" if archived else "/api/bookmarks/"
    offset = 0
    for _ in range(PAGES):
        page = get(path, dict(limit=LIMIT, offset=offset, modified_since=since,
                              sort="modified_desc", unread="off", shared="off"))
        require(isinstance(page, dict) and "error" not in page and not page.get("errors"))
        count, entries = page["count"], page["results"]
        require(type(count) is int and count >= 0 and isinstance(entries, list)
                and len(entries) <= LIMIT and offset + len(entries) <= count)
        for entry in entries:
            require(isinstance(entry, dict) and entry["is_archived"] is archived
                    and type(entry["unread"]) is bool)
            yield entry
        offset += len(entries)
        if offset >= count:
            break
        # Derive offsets locally. The next URL may contain another origin or query.
        require(entries)


def summary(entry, key, stamp):
    url = entry["url"]
    require(isinstance(url, str))
    try:
        parsed = urlsplit(url)
        if (parsed.scheme not in {"http", "https"} or not parsed.hostname
                or parsed.username is not None or parsed.password is not None):
            return None
        host = parsed.hostname
    except ValueError:
        return None
    if not host.isprintable() or len(host) > 253 or re.search(r"[\s%\\]", host):
        return None
    raw = entry["title"]
    require(isinstance(raw, str))
    title = "".join(ch for ch in " ".join(raw.split()) if ch.isprintable()).strip()
    # Some clients use the full URL as the title when a page has no title.
    if not title or re.search(r"https?://", title, re.IGNORECASE):
        title = host
    title = title[:120]
    status = "已归档" if entry["is_archived"] else "收藏"
    if entry["unread"]:
        status += " · 待读"
    return dict(id=key, title=title, text=f"{status} · {host}\n{title}", timestamp=stamp.isoformat())


def read(get, scope, now):
    # /api/user/profile/ exposes preferences only. The fixed label survives token rotation.
    require(isinstance(scope, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", scope))
    start = now - timedelta(days=30)
    since = start.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    latest = {}
    for archived in (False, True):
        for entry in bookmarks(get, archived, since):
            require(type(entry["id"]) is int and entry["id"] > 0)
            stamp = datetime.fromisoformat(entry["date_modified"])
            require(stamp.tzinfo is not None)
            if not start < stamp <= now:
                continue
            key = str(entry["id"])
            stamp = stamp.astimezone(timezone.utc)
            # An item may be archived between the two requests. Keep its most recent state.
            if key not in latest or latest[key][0] <= stamp:
                latest[key] = stamp, summary(entry, key, stamp)
    return scope, [row for _, row in latest.values() if row is not None]
