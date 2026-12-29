"""Personal to-do completions, workout totals and daily time summaries."""
from __future__ import annotations

from contextlib import closing
from datetime import date, datetime, timezone
from hashlib import sha256
from http.client import HTTPSConnection
import json
import re
from uuid import UUID

import publish


def require(valid):
    if not valid:
        raise ValueError("Invalid account or activity response.")


def identifier(value):
    require(isinstance(value, str) and str(UUID(value)) == value.lower())
    return value.lower()


def instant(value):
    parsed = datetime.fromisoformat(value)
    require(parsed.tzinfo is not None)
    return parsed.astimezone(timezone.utc)


def objects(values, maximum):
    require(isinstance(values, list) and len(values) <= maximum and all(isinstance(v, dict) for v in values))
    return values


def number(value, maximum):
    require(type(value) in (int, float) and 0 <= value <= maximum)
    return value


def get(host, path, headers):
    # No redirect handler. Credentials only travel to a hard-coded API host.
    headers = {"Accept": "application/json", "User-Agent": "PersonOS-Hub (https://github.com/2049lab/personos-hub)",
               **headers}
    with closing(HTTPSConnection(host, timeout=10)) as connection:
        connection.request("GET", path, headers=headers)
        with connection.getresponse() as response:
            require(response.status == 200)
            data = response.read(publish.MAX_BYTES + 1)
            require(len(data) <= publish.MAX_BYTES and not response.length)
    result = json.loads(data.decode(), object_pairs_hook=publish.unique_fields)
    if isinstance(result, dict):
        require("error" not in result and not result.get("errors"))
    return result


def hevy(token, account):
    host = "api.hevyapp.com"
    headers = {"api-key": token}
    owner = identifier(get(host, "/v1/user/info", headers)["data"]["id"])
    page = get(host, "/v1/workouts?page=1&pageSize=10", headers)
    require(type(page["page"]) is int and page["page"] == 1)
    rows = []
    for workout in objects(page["workouts"], 10):
        start = instant(workout["start_time"])
        end = instant(workout["end_time"])
        seconds = int(number((end - start).total_seconds(), 7 * 86400))
        exercises = objects(workout["exercises"], 500)
        sets = sum(len(objects(exercise["sets"], 500)) for exercise in exercises)
        minutes, remainder = divmod(seconds, 60)
        duration = f"{minutes} min" if minutes else f"{remainder} s"
        if minutes and remainder:
            duration += f" {remainder} s"
        rows.append(dict(id=identifier(workout["id"]), title=f"Hevy · Workout · {duration}",
                         timestamp=start.isoformat(timespec="seconds").replace("+00:00", "Z"),
                         text=f"Duration {seconds} s · Exercises {len(exercises)} · Sets {sets}"))
    return owner, rows


def habitica(token, account):
    owner = identifier(account)
    result = get("habitica.com", "/api/v3/tasks/user?type=completedTodos&history=false", {
        "x-api-user": owner, "x-api-key": token, "x-client": f"{owner}-PersonOS-Hub",
    })
    require(result["success"] is True)
    rows = []
    for task in objects(result["data"], 30):
        require(identifier(task["userId"]) == owner and task["type"] == "todo" and task["completed"] is True)
        # Personal copies can carry titles written by a group or challenge organizer.
        if (task.get("group") or {}).get("id") or (task.get("challenge") or {}).get("id"):
            continue
        key = identifier(task.get("_id") or task.get("id"))
        if "id" in task:
            require(identifier(task["id"]) == key)
        title = task["text"]
        require(isinstance(title, str) and token not in title)
        title = "".join(c for c in " ".join(title.split()) if c.isprintable()).strip()
        require(title)
        if len(title.encode()) > 512:
            title = title.encode()[:509].decode(errors="ignore") + "…"
        rows.append(dict(id=sha256(f"habitica/{owner}/{key}".encode()).hexdigest(), title=title,
                         timestamp=instant(task["dateCompleted"]).isoformat(timespec="seconds").replace("+00:00", "Z"),
                         text="Habitica · Completed to-do · " + title))
    return owner, rows


def rescuetime(token, account):
    # Daily summaries contain no owner ID. The user supplies a stable account label.
    require(isinstance(account, str) and 0 < len(account.strip()) <= 256 and account.isprintable()
            and token not in account)
    result = get("www.rescuetime.com", "/anapi/daily_summary_feed", {"Authorization": "Bearer " + token})
    rows = []
    for entry in objects(result, 14):
        day = date.fromisoformat(entry["date"]).isoformat()
        require(entry["date"] == day)
        hours = number(entry["total_hours"], 48)
        summary = [f"Tracked {hours:.2f} h"]
        if entry.get("productivity_pulse") is not None:
            summary.append(f"Productivity Pulse {number(entry['productivity_pulse'], 100):g}/100")
        for field, label in (("all_productive_percentage", "Productive"),
                             ("all_distracting_percentage", "Distracting")):
            if entry.get(field) is not None:
                summary.append(f"{label} {number(entry[field], 100):g}%")
        # This is a date-only summary in the account timezone. Noon UTC is a display anchor.
        rows.append(dict(id=day, title=f"RescueTime · {day} · {hours:.2f} h",
                         timestamp=f"{day}T12:00:00Z", text=" · ".join(summary)))
    return account.strip(), rows


READERS = {"hevy": hevy, "habitica": habitica, "rescuetime": rescuetime}


def export(slug, folder, token, account=None):
    require(isinstance(token, str) and re.fullmatch(r"[A-Za-z0-9._~+/=-]{8,4096}", token))
    owner, rows = READERS[slug](token, account)
    if not rows:
        return 0
    scope = sha256(f"{slug}/{owner}".encode()).hexdigest()
    for row in rows:
        row.update(source=slug, account=scope)
    data = json.dumps(sorted(rows, key=lambda row: row["id"]), ensure_ascii=False).encode()
    require(token.encode() not in data)
    return publish.publish(folder / f"{slug}.posfeed", data)
