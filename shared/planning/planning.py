"""Personal plans, daily habit journals and recent goal measurements."""
from __future__ import annotations

from contextlib import closing
from datetime import date, datetime, time, timedelta, timezone
from hashlib import sha256
from http.client import HTTPSConnection
import json
import math
import re
from time import sleep
from urllib.parse import quote_plus, urlencode

import publish


def require(condition):
    if not condition:
        raise ValueError("Invalid grant or service response.")


def value(text):
    require(isinstance(text, str) and text.strip() and "\0" not in text)
    return text.strip()


def identifier(text):
    require(isinstance(text, str) and re.fullmatch(r"[a-zA-Z0-9._:-]{1,240}", text))
    return text


def number(amount):
    require(type(amount) in (float, int) and math.isfinite(amount))
    return amount


def items(rows):
    require(isinstance(rows, list) and len(rows) <= 2000 and all(isinstance(row, dict) for row in rows))
    return rows


def record(key, name, when, *parts):
    title = "".join(c for c in " ".join(value(name).split()) if c.isprintable())
    if len(title.encode()) > 512:
        title = title.encode()[:509].decode(errors="ignore") + "…"
    return dict(id=key, title=title, timestamp=when.isoformat(timespec="seconds"), text="\n".join(parts))


def get(host, path, headers, **params):
    """One bounded request. Never follow redirects, remote links or retries."""
    if params:
        path += "?" + urlencode(params)
    headers = {"Accept": "application/json", "User-Agent": "PersonOS-Hub"} | headers
    with closing(HTTPSConnection(host, timeout=10)) as conn:
        conn.request("GET", path, headers=headers)
        with conn.getresponse() as response:
            require(response.status == 200)
            data = response.read(publish.MAX_BYTES + 1)
            require(len(data) <= publish.MAX_BYTES and not response.length)
    result = json.loads(data.decode(), object_pairs_hook=publish.unique_fields)
    if isinstance(result, dict):
        require(not result.get("error") and not result.get("errors") and result.get("success") is not False)
    return result


def day_start():
    # A date-only plan has no recorded completion time. Resolve the offset at local midnight.
    return datetime.combine(date.today(), time.min).astimezone()


def marvin(token):
    host = "serv.amazingmarvin.com"
    headers = {"X-API-Token": token}
    owner = identifier(get(host, "/api/me", headers)["userId"])
    sleep(3)  # Marvin permits at most one query every three seconds.
    start = day_start()
    day = start.date().isoformat()
    plans = get(host, "/api/todayItems", headers, date=day)
    rows = []
    for plan in items(plans):
        if plan.get("deletedAt") or plan.get("_deleted") or plan.get("type") == "category":
            continue
        project = plan.get("type") == "project"
        require(plan.get("db", "Tasks") in ("Tasks", "Categories"))
        if plan.get("db") == "Categories" and not project:
            continue
        done = plan.get("done", False)
        require(type(done) is bool)
        details = [("Project" if project else "Task") + " · " + ("completed" if done else "open"),
                   "Daily plan · " + day]
        if plan.get("dueDate"):
            details.append("Due · " + date.fromisoformat(value(plan["dueDate"])).isoformat())
        rows.append(record(identifier(plan["_id"]), plan["title"], start, *details))
    return owner, rows


def habitify(token, account):
    owner = value(account)
    require(len(owner.encode()) <= 512 and owner.isprintable() and token not in owner)
    start = day_start()
    day = start.date().isoformat()
    journal = get("api.habitify.me", "/v2/habits/journal", {"X-API-Key": token}, date=day)
    rows = []
    for habit in items(journal["data"]):
        status = habit["status"]
        require(status in ("completed", "skipped", "failed", "inprogress"))
        details = ["Daily status · " + status]
        progress = habit.get("progress")
        if progress is not None:
            require(isinstance(progress, dict))
            if progress.get("current") is not None and progress.get("target") is not None:
                period = progress["periodicity"]
                require(period in ("daily", "weekly", "monthly", "yearly"))
                current, target = number(progress["current"]), number(progress["target"])
                details.append(f"{period} · {current} / {target} {value(progress['unit'])}")
        rows.append(record(day + "/" + identifier(habit["id"]), habit["name"], start, *details))
    return owner, rows


def beeminder(token):
    since = int((datetime.now(timezone.utc) - timedelta(days=7)).timestamp())
    account = get("www.beeminder.com", "/api/v1/users/me.json", {},
                  diff_since=since, skinny="true", auth_token=token)
    owner = identifier(account["username"])
    rows = []
    for goal in items(account["goals"]):
        if number(goal["updated_at"]) < since:
            continue
        point = goal.get("last_datapoint")
        if point is None:
            continue
        when = datetime.fromtimestamp(number(point["timestamp"]), timezone.utc)
        key = identifier(goal["id"]) + "/" + identifier(point["id"])
        measurement = str(number(point["value"]))
        if goal.get("gunits"):
            measurement += " " + value(goal["gunits"])
        rows.append(record(key, goal.get("title") or goal["slug"], when, "Goal progress · " + measurement))
    return owner, rows


def export(slug, folder, token, account=None):
    require(isinstance(token, str) and re.fullmatch(r"[!-~]{8,4096}", token))
    if slug == "amazingmarvin":
        owner, rows = marvin(token)
    elif slug == "habitify":
        owner, rows = habitify(token, account)
    elif slug == "beeminder":
        owner, rows = beeminder(token)
    else:
        raise ValueError("Unknown service.")
    if not rows:
        return 0
    scope = sha256((slug + "/" + owner).encode()).hexdigest()
    for row in rows:
        row.update(source=slug, account=scope)
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    require(all(secret.encode() not in data for secret in (token, quote_plus(token), json.dumps(token)[1:-1])))
    return publish.publish(folder / (slug + ".posfeed"), data)
