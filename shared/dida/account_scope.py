"""Read TickTick and DIDA personal task snapshots using their regional Open APIs."""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, time, timedelta, timezone
from hashlib import sha256
from http.client import HTTPSConnection
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import publish


HOSTS = {"dida": "api.dida365.com", "ticktick": "api.ticktick.com"}
FILTER = "/open/v1/task/filter"
COMPLETED = "/open/v1/task/completed"
MAX_PROJECTS = 20


def require(condition):
    if not condition:
        raise ValueError("Invalid task grant or service response.")


def text(value):
    require(isinstance(value, str) and value.strip() and "\0" not in value)
    return value.strip()


def identifier(value):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,128}", value))
    return value


def query(conn, token, path, body=None):
    # Both read-only task searches use POST. No submitted path or redirect may select an operation.
    headers = {"Authorization": "Bearer " + token, "Accept": "application/json",
               "User-Agent": "2049lab/PersonOS-Hub/0.1.0 (https://github.com/2049lab/personos-hub)"}
    if body is not None:
        require(path in (FILTER, COMPLETED))
        headers["Content-Type"] = "application/json"
        conn.request("POST", path, body=json.dumps(body).encode(), headers=headers)
    else:
        require(re.fullmatch(r"/open/v1/project/[A-Za-z0-9_-]{1,128}/members", path))
        conn.request("GET", path, headers=headers)
    with conn.getresponse() as response:
        require(response.status == 200)
        limit = publish.MAX_BYTES if body is not None else 256 * 1024
        data = response.read(limit + 1)
        require(len(data) <= limit and not response.length)
    rows = json.loads(data.decode("utf-8"), object_pairs_hook=publish.unique_fields)
    require(isinstance(rows, list) and len(rows) <= (200 if body is not None else 2000))
    require(all(isinstance(row, dict) for row in rows))
    return rows


def instant(value):
    moment = datetime.fromisoformat(text(value))
    require(moment.tzinfo is not None)
    return moment.astimezone(timezone.utc)


def wire_date(moment):
    return moment.isoformat(timespec="milliseconds").replace("+00:00", "+0000")


def record(task, completed, observed, since):
    key = identifier(task["id"])
    title = "".join(c for c in " ".join(text(task["title"]).split()) if c.isprintable())
    if len(title.encode()) > 512:
        title = title.encode()[:509].decode(errors="ignore") + "…"
    if completed:
        when = instant(task["completedTime"])
        if not since <= when <= observed:
            return None
        # A repeating task can share an ID with the next open occurrence.
        key = "done/" + key + "/" + when.isoformat(timespec="microseconds")
        parts = ["Completed"]
    else:
        key = "open/" + key
        # The task API does not promise a creation or modification timestamp.
        when = datetime.combine(observed.astimezone().date(), time.min).astimezone()
        parts = ["Open on " + when.date().isoformat()]
    for field, label in (("startDate", "Start"), ("dueDate", "Due")):
        if task.get(field):
            moment = instant(task[field])
            if task.get("isAllDay") is True and task.get("timeZone"):
                try:
                    zone = ZoneInfo(text(task["timeZone"]))
                except ZoneInfoNotFoundError:
                    # Preserve the absolute instant if the host lacks this zone.
                    pass
                else:
                    parts.append(label + " · " + moment.astimezone(zone).date().isoformat())
                    continue
            parts.append(label + " · " + moment.isoformat(timespec="seconds"))
    return dict(id=key, title=title, text="\n".join(parts), timestamp=when.isoformat(timespec="seconds"))


def membership(conn, token, project):
    """Only keep the caller's username in memory. Never retain collaborator profiles."""
    members = query(conn, token, "/open/v1/project/" + project + "/members")
    owners = []
    shared = False
    for member in members:
        require(type(member.get("self", False)) is bool)
        if member.get("self"):
            owners.append(text(member["username"]))
        else:
            shared = True
    require(len(owners) <= 1)
    return shared, owners[0] if owners else None


def read(conn, token, observed):
    since = observed - timedelta(days=7)
    opened = query(conn, token, FILTER, {"status": [0], "kind": ["TEXT", "CHECKLIST"]})
    finished = query(conn, token, COMPLETED, {"startDate": wire_date(since), "endDate": wire_date(observed)})
    scopes, rows = {}, {}
    for completed, tasks in ((False, opened), (True, finished)):
        for task in tasks:
            require(type(task["status"]) is int and task["status"] in (-1, 0, 2))
            if task["status"] != (2 if completed else 0) or task.get("kind", "TEXT") not in ("TEXT", "TASK", "CHECKLIST"):
                continue
            project = identifier(task["projectId"])
            assignee = task.get("assigneeUsername")
            if re.fullmatch(r"inbox[0-9]*", project):
                if assignee:
                    continue
            else:
                if project not in scopes:
                    if len(scopes) >= MAX_PROJECTS:
                        continue
                    scopes[project] = membership(conn, token, project)
                shared, owner = scopes[project]
                if (shared or assignee) and (not owner or assignee != owner):
                    continue
            row = record(task, completed, observed, since)
            if row is not None:
                require(rows.setdefault(row["id"], row) == row)
    return list(rows.values())


def now():
    return datetime.now(timezone.utc)


def export(slug: str, folder: Path, token: str, account: str) -> int:
    require(slug in HOSTS and isinstance(token, str) and re.fullmatch(r"[!-~]{8,4096}", token))
    owner = text(account)
    require(len(owner.encode()) <= 512 and owner.isprintable() and token not in owner)
    with closing(HTTPSConnection(HOSTS[slug], timeout=10)) as conn:
        rows = read(conn, token, now())
    if not rows:
        return 0
    scope = sha256((slug + "/" + owner).encode()).hexdigest()
    for row in rows:
        row.update(source=slug, account=scope)
    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    require(json.dumps(token, ensure_ascii=False)[1:-1].encode() not in payload)
    return publish.publish(folder / f"{slug}.posfeed", payload)
