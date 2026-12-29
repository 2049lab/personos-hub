"""Read one bounded personal bookmark, notification or time-tracking snapshot."""
from __future__ import annotations

import base64
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
import fcntl
import hashlib
from http.client import HTTPSConnection
import json
import math
import os
from pathlib import Path
import re
import stat
import sys
from urllib.parse import urlencode, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish

HOSTS = {"raindrop": "api.raindrop.io", "githubnotifications": "api.github.com",
         "toggl": "api.track.toggl.com", "clockify": "api.clockify.me", "harvest": "api.harvestapp.com"}


class ServiceError(ValueError):
    """Messages never contain a credential, record or server error body."""


def require(ok):
    if not ok:
        raise ServiceError("Invalid or incomplete service response.")


def text(value):
    require(isinstance(value, str) and value.strip() and "\0" not in value)
    return value.strip()


def key(value):
    value = str(value) if type(value) is int and value > 0 else text(value)
    require(re.fullmatch(r"[A-Za-z0-9_-]{1,256}", value))
    return value


def stamp(value):
    when = datetime.fromisoformat(text(value))
    require(when.tzinfo is not None)
    return when.astimezone(timezone.utc)


def utc(value):
    return value.isoformat(timespec="seconds").replace("+00:00", "Z")


def items(data, maximum):
    require(isinstance(data, list) and len(data) <= maximum and all(isinstance(v, dict) for v in data))
    return data


def row(identifier, name, when, *lines):
    title = "".join(c for c in " ".join(text(name).split()) if c.isprintable())
    if len(title.encode()) > 512:
        title = title.encode()[:509].decode(errors="ignore") + "…"
    body = "\n".join(text(line) for line in lines if line)
    return dict(id=identifier, title=title, text=body, timestamp=utc(when))


class API:
    """Only fixed origins receive authorization. HTTPSConnection never follows redirects."""

    def __init__(self, slug, token):
        if slug not in HOSTS or not isinstance(token, str) or not re.fullmatch(r"[A-Za-z0-9._~+/=-]{1,4096}", token):
            raise ServiceError("Check service and access token.")
        self.slug = slug
        self.headers = {"Accept": "application/json", "User-Agent": "PersonOS-Hub (https://github.com/2049lab/personos-hub)"}
        if slug == "clockify":
            self.headers["X-Api-Key"] = token
        elif slug == "toggl":
            basic = base64.b64encode((token + ":api_token").encode()).decode()
            self.headers["Authorization"] = "Basic " + basic
        else:
            self.headers["Authorization"] = "Bearer " + token
        if slug == "githubnotifications":
            self.headers["X-GitHub-Api-Version"] = "2026-03-10"

    def get(self, path, *, account=None, **params):
        headers = dict(self.headers)
        host = HOSTS[self.slug]
        if self.slug == "harvest":
            if account is None:
                host = "id.getharvest.com"
            else:
                headers["Harvest-Account-Id"] = key(account)
        target = path + ("?" + urlencode(params) if params else "")
        with closing(HTTPSConnection(host, timeout=10)) as conn:
            conn.request("GET", target, headers=headers)
            with conn.getresponse() as response:
                if response.status != 200:
                    raise ServiceError("Check access and service rate limits.")
                payload = response.read(publish.MAX_BYTES + 1)
                require(len(payload) <= publish.MAX_BYTES and not response.length)
        data = json.loads(payload.decode(), object_pairs_hook=publish.unique_fields)
        if isinstance(data, dict):
            require(data.get("result") is not False and "error" not in data and "errors" not in data)
        return data


def bookmarks(api):
    owner = key(api.get("/rest/v1/user")["user"]["_id"])
    group = api.get("/rest/v1/raindrops/0", sort="-created", page=0, perpage=50)
    rows = []
    for v in items(group["items"], 50):
        creator = v.get("creatorRef")
        if key(creator["_id"] if creator else v["user"]["$id"]) != owner:
            continue
        link = urlsplit(text(v["link"]))
        if link.scheme not in {"http", "https"} or not link.hostname or link.username is not None:
            continue
        clean = link._replace(query="", fragment="").geturl()
        tags = v.get("tags", [])
        require(isinstance(tags, list))
        rows.append(row(key(v["_id"]), v.get("title") or link.hostname, stamp(v["created"]), clean,
                        " ".join("#" + text(tag) for tag in tags), v.get("note")))
    return owner, rows


def notifications(api):
    owner = key(api.get("/user")["id"])
    threads = api.get("/notifications", all="true", participating="true", per_page=50)
    rows = []
    for v in items(threads, 50):
        subject = v["subject"]
        require(type(v["unread"]) is bool)
        rows.append(row(key(v["id"]), subject["title"], stamp(v["updated_at"]),
                        text(v["repository"]["full_name"]), text(subject["type"]) + " · " + text(v["reason"]),
                        "Unread" if v["unread"] else "Read"))
    return owner, rows


def tracked_time(api, now):
    # Use completed intervals only. Ignore partial timers, hourly rates and client data.
    since = now - timedelta(days=7)
    clockify = api.slug == "clockify"
    if clockify:
        profile = api.get("/api/v1/user")
        owner, workspace = key(profile["id"]), key(profile["activeWorkspace"])
        data = api.get(f"/api/v1/workspaces/{workspace}/user/{owner}/time-entries",
                       start=utc(since), end=utc(now), page=1, **{"page-size": 200, "in-progress": "false"})
    else:
        owner = key(api.get("/api/v9/me")["id"])
        data = api.get("/api/v9/me/time_entries", start_date=utc(since), end_date=utc(now))
    rows = []
    for v in items(data, 200 if clockify else 2000):
        if clockify:
            require(key(v["userId"]) == owner and key(v["workspaceId"]) == workspace)
            interval = v["timeInterval"]
            start, end = interval["start"], interval.get("end")
        else:
            require(key(v["user_id"]) == owner)
            if v.get("server_deleted_at"):
                continue
            start, end = v["start"], v.get("stop")
        if end is None:
            continue
        start, end = stamp(start), stamp(end)
        require(end >= start)
        if not since <= start < end <= now:
            continue
        duration = int((end - start).total_seconds())
        if not clockify:
            duration = v["duration"]
            require(type(duration) is int and duration >= 0)
        name = v.get("description") or ("Clockify" if clockify else "Toggl Track")
        rows.append(row(key(v["id"]), name, start, f"{utc(start)} – {utc(end)}", f"{duration} s"))
    return owner, rows


def harvest(api, now):
    # The Harvest ID login and the same person inside an account have different user IDs.
    profile = api.get("/api/v2/accounts")
    owner = key(profile["user"]["id"])
    accounts = [key(v["id"]) for v in items(profile["accounts"], 100) if v["product"] == "harvest"]
    require(0 < len(accounts) <= 8 and len(accounts) == len(set(accounts)))
    today = now.date()
    since = today - timedelta(days=6)
    rows = []
    for account in accounts:
        member = key(api.get("/v2/users/me", account=account)["id"])
        page = api.get("/v2/time_entries", account=account, user_id=member, per_page=200,
                       is_running="false", **{"from": since.isoformat(), "to": today.isoformat()})
        for v in items(page["time_entries"], 200):
            require(key(v["user"]["id"]) == member)
            spent = date.fromisoformat(v["spent_date"])
            if v["is_running"] or not since <= spent <= today:
                continue
            hours = v["hours"]
            require(type(hours) in (int, float) and math.isfinite(hours) and hours >= 0)
            name = text(v["project"]["name"]) + " · " + text(v["task"]["name"])
            rows.append(row(account + "/" + key(v["id"]), name, stamp(v["updated_at"]),
                            f"{spent.isoformat()} · {hours:g} h", v.get("notes")))
    return owner, rows


def collect(api):
    now = datetime.now(timezone.utc)
    if api.slug == "raindrop":
        return bookmarks(api)
    if api.slug == "githubnotifications":
        return notifications(api)
    if api.slug == "harvest":
        return harvest(api, now)
    return tracked_time(api, now)


def export(slug, folder, token):
    """Run one read-only service using the credential explicitly provided by the host."""
    api = API(slug, token)
    folder = Path(folder)
    directory = publish.open_folder(folder)
    try:
        flags = os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK
        lock = os.open(f".{slug}.running", flags, 0o600, dir_fd=directory)
    finally:
        os.close(directory)
    try:
        info = os.fstat(lock)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        owner, rows = collect(api)
        if not rows:
            return 0
        account = hashlib.sha256((slug + "/" + owner).encode()).hexdigest()
        for item in rows:
            item.update(source=slug, account=account)
        data = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
        if token.encode() in data or api.headers.get("Authorization", token).encode() in data:
            raise ServiceError("Remove credentials from source records.")
        return publish.publish(folder / f"{slug}.posfeed", data)
    finally:
        os.close(lock)
