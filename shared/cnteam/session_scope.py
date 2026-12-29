"""Read calendar and task summaries through the two official CLIs."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
import re
import subprocess
import time
import unicodedata
from zoneinfo import ZoneInfo

import publish

CHINA = timezone(timedelta(hours=8))
DAY = timedelta(days=1)
LOCAL = "%Y-%m-%d %H:%M:%S"


def require(condition):
    if not condition:
        raise ValueError("Unexpected CLI response or identity")


def checked(data):
    require(isinstance(data, dict) and not data.get("error") and data.get("errcode", 0) == 0
            and data.get("ok", True) is True and data.get("success", True) is True)
    return data


def objects(items, limit=2000):
    require(isinstance(items, list) and len(items) <= limit and all(isinstance(i, dict) for i in items))
    return items


def opaque(value):
    require(isinstance(value, str) and 0 < len(value) <= 2048 and value.isprintable()
            and not value.startswith("-") and value.strip() == value)
    return value


def stamp(value):
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def instant(raw, tz=CHINA):
    if isinstance(raw, dict):
        raw = raw.get("dateTime") or raw["date"]
    value = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    return value.replace(tzinfo=tz) if value.tzinfo is None else value


def digest(*parts):
    return sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()


def record(kind, keys, title, when, detail):
    if not isinstance(title, str):
        return
    title = " ".join("".join(c if unicodedata.category(c) not in {"Cc", "Cf"} else " "
                             for c in title).split()).encode()[:512].decode(errors="ignore").strip()
    if title:
        return dict(id=digest(kind, *keys), title=title, timestamp=stamp(when), text=f"{title}\n{kind} · {detail}")


def calendar(keys, title, begin, finish, recurring, start, end):
    require(begin <= finish)
    if not start <= begin < end:
        return
    if recurring:
        keys = (*keys, stamp(begin))
    return record("日程", keys, title, begin, f"{begin.isoformat()} – {finish.isoformat()}")


def pages(fetch, items, more, next_key, limit, size):
    seen = set()
    cursor = None
    for _ in range(limit):
        data = checked(fetch(cursor))
        yield from objects(data[items], size)
        cursor = data.get(next_key)
        if data[more] is False:
            require(not cursor)
            return
        require(data[more] is True and opaque(cursor) not in seen)
        seen.add(cursor)
    raise ValueError("Incomplete traversal")


def command(args, deadline):
    budget = min(18, deadline - time.monotonic())
    require(budget > 0)
    env = {k: os.environ[k] for k in ("PATH", "HOME", "TMPDIR", "USER", "LANG", "LC_ALL") if k in os.environ}
    result = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, env=env, timeout=budget)
    require(result.returncode == 0 and len(result.stdout) <= publish.MAX_BYTES)
    return checked(json.loads(result.stdout.decode(), object_pairs_hook=publish.unique_fields))


def ding_events(run, start, end):
    books = run("calendar", "book", "list")
    require(books.get("success") is True)
    selected = [opaque(book["calendarId"]) for book in objects(books["result"])
                if book.get("privilege") == "owner" and book.get("type") == "primary"]
    require(1 <= len(selected) <= 3)

    def fetch(cursor):
        args = ["calendar", "event", "list", "--calendar-id", cid, "--start", start.isoformat(),
                "--end", end.isoformat(), "--limit", "100"]
        if cursor:
            args.extend(["--cursor", cursor])
        data = run(*args)
        require(data.get("success") is True)
        return data["result"]

    for cid in selected:
        for item in pages(fetch, "events", "hasMore", "nextCursor", 3, 100):
            require(item.get("calendarId", cid) == cid)
            state = item.get("status") or item.get("eventStatus") or item.get("event_status") or ""
            if state.lower() in {"cancelled", "canceled", "deleted"} or item.get("responseStatus") == "declined":
                continue
            key = opaque(item.get("id") or item.get("eventId"))
            begin = instant(item.get("start") or item.get("startTime") or item["startDateTime"])
            finish = instant(item.get("end") or item.get("endTime") or item["endDateTime"])
            repeat = item.get("recurrence") or item.get("recurringEventId") or item.get("originalStartTime")
            yield calendar((cid, key), item.get("summary") or item.get("title"), begin, finish, repeat, start, end)


def ding_tasks(run, start, end):
    for done in (False, True):
        response = run("todo", "+get-my-tasks", "--status", str(done).lower(), "--role-types", "executor",
                       "--plan-finish-start", str(int(start.timestamp()) * 1000),
                       "--plan-finish-end", str(int(end.timestamp()) * 1000), "--all", "--max-pages", "5")
        data = checked(response.get("data", response))
        require(data.get("complete") is True)
        for item in objects(data["todos"], 100):
            due = item.get("dueTime") or item.get("planFinishDate") or item.get("due")
            if not due:
                continue
            when = datetime.fromtimestamp(int(due) / 1000, CHINA)
            if start <= when < end:
                key = opaque(item.get("taskId") or item.get("id") or item.get("todoTaskId"))
                status = "已完成" if done else "未完成"
                yield record("待办", (key,), item.get("subject") or item.get("title"),
                             when, f"{status} · 截止 {when.isoformat()}")


def ding(account, today, deadline):
    require(re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.@-]{0,127}:[a-zA-Z0-9_][a-zA-Z0-9_.@-]{0,127}", account))

    def run(*args):
        return command(["dws", "--profile", account, *args, "--format", "json"], deadline)

    def verify():
        data = run("auth", "status", "--readonly")
        require(data.get("success") is True and data.get("authenticated") is True
                and [data["corp_id"], data["user_id"]] == account.split(":"))

    verify()
    start, end = today - 3 * DAY, today + 8 * DAY
    yield from ding_events(run, start, end)
    yield from ding_tasks(run, start, end)
    verify()


def wecom_identity(data):
    """Only accept unambiguous human identifiers, never bot IDs or names."""
    ids = set()
    for key, value in data.items():
        key = key.lower().replace("_", "")
        if key in {"userid", "authuserid", "authorizeduserid", "owneruserid", "authorizeruserid"}:
            ids.add(opaque(value))
        elif key in {"user", "userinfo", "authuser", "authuserinfo", "authorizer", "authorizerinfo",
                     "authorizeduser", "authorizeduserinfo", "owner", "ownerinfo"} and isinstance(value, dict):
            ids.update(wecom_identity(value))
    return ids


def wecom_zone(info):
    if not info:
        return CHINA
    if info.get("timezone_id"):
        return ZoneInfo(info["timezone_id"])
    if "timezone_offset" in info:
        return timezone(timedelta(seconds=info["timezone_offset"]))
    return CHINA


def wecom_events(run, account, start, end):
    data = run("calendar", "schedules", "list", query={
        "begin_time": start.strftime(LOCAL), "end_time": (end - timedelta(seconds=1)).strftime(LOCAL),
    })
    events = objects(data["schedule_list"])
    require(data.get("schedule_list_count", len(events)) == len(events))
    for item in events:
        if item.get("is_share_cal") is not False:
            continue
        if not any(a.get("userid") == account for a in objects(item.get("attendees") or [])):
            continue
        tz = wecom_zone(item.get("timezone"))
        begin = instant(item["begin_time"], tz)
        finish = instant(item["end_time"], tz)
        repeat = (item.get("repeat_rule") or {}).get("is_repeat") is True
        key = opaque(item["schedule_id"])
        yield calendar((key,), item.get("subject"), begin, finish, repeat, start, end)


def wecom_tasks(run, account, start, end):
    def fetch(cursor):
        query = dict(create_begin_time=start.strftime(LOCAL),
                     create_end_time=(end - timedelta(seconds=1)).strftime(LOCAL),
                     status_filter=["finished", "proceed"], limit=20)
        if cursor:
            query["cursor"] = cursor
        return run("todo", "list", query=query)

    for task in pages(fetch, "items", "has_more", "next_cursor", 5, 20):
        blocked = {"removed", "reject", "notshow"}
        if task.get("user_status") in blocked:
            continue
        created = (task.get("creator") or {}).get("userid") == account
        assigned = any(u.get("userid") == account and u.get("user_status") not in blocked
                       for u in objects(task.get("followers") or []))
        if not (created or assigned):
            continue
        if not start <= instant(task["create_time"]) < end:
            continue
        updated = instant(task.get("update_time") or task["create_time"])
        status = {"finished": "已完成", "proceed": "进行中"}[task["status"]]
        detail = ("我创建的" if created else "分派给我") + " · " + status
        deadline = task.get("deadline") or {}
        if deadline.get("type") in {"date", "datetime"} and deadline.get("value"):
            due = instant(deadline["value"])
            detail += " · 截止 " + (due.date().isoformat() if deadline["type"] == "date" else due.isoformat())
        yield record("待办", (opaque(task["todo_id"]),), task.get("title"), updated, detail)


def wecom(account, today, deadline):
    require(re.fullmatch(r"wo[a-zA-Z0-9_-]{1,126}", account))

    def run(*args, query=None):
        command_args = ["wecom-cli", *args]
        if query is not None:
            command_args.extend(["--json", json.dumps(query, separators=(",", ":"))])
        data = command(command_args, deadline)
        return checked(data.get("data", data))

    require(wecom_identity(run("identity", "whoami")) == {account})
    yield from wecom_events(run, account, today - 3 * DAY, today + 8 * DAY)
    yield from wecom_tasks(run, account, today - 13 * DAY, today + DAY)
    require(wecom_identity(run("identity", "whoami")) == {account})


def collect(slug, account):
    reader = {"dingtalk": ding, "wecom": wecom}[slug]
    today = datetime.now(CHINA).replace(hour=0, minute=0, second=0, microsecond=0)
    owner = digest(slug, account)
    records = {}
    for item in reader(account, today, time.monotonic() + 135):
        if item is None:
            continue
        row = dict(item, source=slug, account=owner)
        require(records.setdefault(row["id"], row) == row)
    return sorted(records.values(), key=lambda r: (r["timestamp"], r["id"]))
