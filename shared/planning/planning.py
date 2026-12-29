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
        if habit.get("type") is not None:
            require(habit["type"] in ("good", "bad"))
            details.append("Habit to build" if habit["type"] == "good" else "Habit to break")
        progress = habit.get("progress")
        if progress is not None:
            require(isinstance(progress, dict))
            if all(progress.get(k) is not None for k in ("current", "target", "periodicity", "unit")):
                period = progress["periodicity"]
                require(period in ("daily", "weekly", "monthly", "yearly"))
                current, target = number(progress["current"]), number(progress["target"])
                details.append(f"{period} · {current} / {target} {value(progress['unit'])}")
        rows.append(record(day + "/" + identifier(habit["id"]), habit["name"], start, *details))
    return owner, rows


def measurement(goal, point, owner, since):
    # A backdated correction belongs to its measurement time, but enters the window at edit time.
    if point.get("updated_at") is not None and number(point["updated_at"]) < since:
        return None
    if point.get("creator") not in (None, owner) or point.get("is_dummy"):
        return None
    if point.get("is_initial") and goal.get("goal_type") != "biker":
        return None
    when = datetime.fromtimestamp(number(point["timestamp"]), timezone.utc)
    key = identifier(goal["id"]) + "/" + identifier(point["id"])
    amount = str(number(point["value"]))
    if goal.get("gunits"):
        amount += " " + value(goal["gunits"])
    details = ["Goal progress · " + amount]
    if point.get("daystamp"):
        # A custom deadline can move a measurement to another Beeminder calendar day.
        day = datetime.strptime(value(point["daystamp"]), "%Y%m%d").date()
        details.append("Goal day · " + day.isoformat())
    return record(key, goal.get("title") or goal["slug"], when, *details)


def beeminder(token):
    since = int((datetime.now(timezone.utc) - timedelta(days=7)).timestamp())
    account = get("www.beeminder.com", "/api/v1/users/me.json", {},
                  diff_since=since, emaciated="true", auth_token=token)
    owner = identifier(account["username"])
    rows = []
    for goal in items(account["goals"]):
        for point in items(goal["datapoints"]):
            row = measurement(goal, point, owner, since)
            if row is not None:
                require(len(rows) < 2000)
                rows.append(row)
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
