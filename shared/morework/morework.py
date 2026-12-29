"""Collect host-only meetings, authored pull requests and assigned tasks from one grant."""
from __future__ import annotations

import base64
from contextlib import closing
from datetime import datetime, timedelta, timezone
import hashlib
from http.client import HTTPSConnection
import json
from pathlib import Path
import re
from urllib.parse import urlencode
from uuid import UUID

import publish


HOSTS = {"zoom": "api.zoom.us", "webex": "webexapis.com", "bitbucket": "api.bitbucket.org",
         "dart": "app.dartai.com", "capsulecrm": "api.capsulecrm.com"}
OAUTH = {"zoom": ("zoom.us", "/oauth/token"), "webex": ("webexapis.com", "/v1/access_token")}


def require(ok):
    if not ok:
        raise ValueError("Check the grant and service response.")


def text(value):
    require(isinstance(value, str) and value.strip() and "\0" not in value)
    return value.strip()


def credential(value):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9._~+/=-]{1,4096}", value))
    return value


def key(value):
    if type(value) is int and value > 0:
        return str(value)
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9._~+/=-]{1,256}", value))
    return value


def items(values):
    require(isinstance(values, list) and len(values) <= 100 and all(isinstance(v, dict) for v in values))
    return values


def stamp(value):
    when = datetime.fromisoformat(text(value))
    require(when.tzinfo is not None)
    return when.astimezone(timezone.utc)


def utc(when):
    return when.isoformat(timespec="seconds").replace("+00:00", "Z")


def row(identifier, title, when, *lines):
    name = "".join(c for c in " ".join(text(title).split()) if c.isprintable())
    if len(name.encode()) > 512:
        name = name.encode()[:509].decode(errors="ignore") + "…"
    return dict(id=identifier, title=name, text="\n".join(text(line) for line in lines if line), timestamp=utc(when))


def request(host, target, *, authorization=None, form=None):
    """No redirects or retries. A refresh grant can be consumed only once."""
    headers = {"Accept": "application/json", "User-Agent": "PersonOS-Hub"}
    body = None
    if authorization:
        headers["Authorization"] = authorization
    if form:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
        body = urlencode(form).encode("ascii")
    with closing(HTTPSConnection(host, timeout=10)) as conn:
        conn.request("POST" if body else "GET", target, headers=headers, body=body)
        with conn.getresponse() as response:
            require(response.status == 200)
            payload = response.read(publish.MAX_BYTES + 1)
            require(len(payload) <= publish.MAX_BYTES and not response.length)
    data = json.loads(payload.decode(), object_pairs_hook=publish.unique_fields)
    require(isinstance(data, dict) and not data.get("error") and not data.get("errors"))
    return data


class API:
    def __init__(self, job, rotated):
        self.slug = job["id"]
        self.host = HOSTS[self.slug]
        self.secrets = set()
        if self.slug in OAUTH:
            self.token = self.refresh(job, rotated)
        else:
            self.token = credential(job["token"])
        self.secrets.add(self.token)

    def refresh(self, job, rotated):
        client = credential(job["clientID"])
        secret = credential(job["clientSecret"])
        old = credential(job["refreshToken"])
        self.secrets.update((client, secret, old))
        form = dict(grant_type="refresh_token", refresh_token=old)
        auth = None
        if self.slug == "zoom":
            encoded = base64.b64encode(f"{client}:{secret}".encode()).decode()
            auth = "Basic " + encoded
            self.secrets.add(encoded)
        else:
            form.update(client_id=client, client_secret=secret)
        reply = request(*OAUTH[self.slug], authorization=auth, form=form)
        new = credential(reply["refresh_token"])
        require(new != reply.get("access_token"))
        if new != old:
            require(new not in self.secrets)
            # Keep the next grant usable even when the following request fails.
            rotated(new)
            self.secrets.add(new)
        require(reply.get("token_type", "Bearer").lower() == "bearer")
        token = credential(reply["access_token"])
        require(token not in self.secrets)
        return token

    def get(self, path, **params):
        target = path + ("?" + urlencode(params, doseq=True) if params else "")
        require(not any(secret in target for secret in self.secrets))
        return request(self.host, target, authorization="Bearer " + self.token)


def zoom(api, now):
    owner = key(api.get("/v2/users/me")["id"])
    since = now - timedelta(days=7)
    page = api.get("/v2/users/me/meetings", type="previous_meetings", page_size=100,
                   timezone="UTC", **{"from": since.date().isoformat(), "to": now.date().isoformat()})
    rows = []
    for meeting in items(page["meetings"]):
        require(key(meeting["host_id"]) == owner)
        if meeting["type"] not in (2, 8) or not meeting.get("start_time"):
            continue
        start = stamp(meeting["start_time"])
        if since <= start <= now:
            duration = meeting["duration"]
            require(type(duration) is int and duration >= 0)
            rows.append(row(key(meeting["uuid"]), meeting["topic"], start,
                            f"Scheduled · {utc(start)} · {duration} min"))
    return owner, rows


def webex(api, now):
    me = api.get("/v1/people/me")
    owner = key(me["id"])
    require(isinstance(me["emails"], list) and me["emails"])
    emails = {text(value).lower() for value in me["emails"]}
    since = now - timedelta(days=7)
    page = api.get("/v1/meetings", meetingType="meeting", max=100, **{"from": utc(since), "to": utc(now)})
    rows = []
    for meeting in items(page["items"]):
        if meeting["meetingType"] != "meeting" or meeting["state"] != "ended":
            continue
        if text(meeting["hostEmail"]).lower() not in emails:
            continue
        start, end = stamp(meeting["start"]), stamp(meeting["end"])
        require(end >= start)
        if since <= start <= end <= now:
            rows.append(row(key(meeting["id"]), meeting["title"], start, f"{utc(start)} – {utc(end)}"))
    return owner, rows


def bitbucket(api, repository):
    require(re.fullmatch(r"[a-zA-Z0-9_-]{1,100}/[a-zA-Z0-9_-][a-zA-Z0-9._-]{0,149}", repository))
    slug = repository.lower()
    author = api.get("/2.0/user", fields="uuid")["uuid"]
    owner = str(UUID(author))
    require(author.lower() == "{" + owner + "}")
    page = api.get(f"/2.0/repositories/{slug}/pullrequests", pagelen=50,
                   q=f'author.uuid="{author}"', sort="-updated_on", state=["OPEN", "MERGED", "DECLINED"],
                   fields="values.id,values.title,values.state,values.updated_on,values.author.uuid,values.destination.repository.uuid")
    rows = []
    for pr in items(page["values"]):
        require(pr["author"]["uuid"] == author and pr["state"] in ("OPEN", "MERGED", "DECLINED"))
        repo = str(UUID(pr["destination"]["repository"]["uuid"]))
        number = key(pr["id"])
        rows.append(row(repo + "/" + number, pr["title"], stamp(pr["updated_on"]),
                        f"{slug} #{number}", pr["state"]))
    require(len(rows) <= 50)
    return owner, rows


def dart(api):
    me = api.get("/api/v0/public/me")
    owner = key(me["id"])
    aliases = {text(v).casefold() for v in (me["email"], me.get("name")) if v}
    page = api.get("/api/v0/public/tasks/list", assignee_id=owner, in_trash="false", o="-updated_at", limit=100)
    rows = []
    for task in items(page["results"]):
        assigned = task.get("assignees") or []
        require(isinstance(assigned, list))
        if task.get("assignee"):
            assigned = [*assigned, task["assignee"]]
        if not any(text(v).casefold() in aliases for v in assigned):
            continue
        rows.append(row(key(task["id"]), task["title"], stamp(task["updatedAt"]),
                        text(task["dartboard"]), text(task["status"])))
    return owner, rows


def capsule(api):
    owner = key(api.get("/api/v2/users/current")["user"]["id"])
    page = api.get("/api/v2/tasks", perPage=100, status="open")
    rows = []
    for task in items(page["tasks"]):
        if not task.get("owner") or key(task["owner"]["id"]) != owner or task["status"] != "OPEN":
            continue
        rows.append(row(key(task["id"]), task["description"], stamp(task["updatedAt"]),
                        task["description"], task["status"], task.get("dueDate")))
    return owner, rows


def export(job, rotated):
    folder = Path(job["output"])
    require(folder.is_absolute() and not folder.is_symlink() and folder.is_dir())
    api = API(job, rotated)
    now = datetime.now(timezone.utc)
    if api.slug in OAUTH:
        owner, rows = zoom(api, now) if api.slug == "zoom" else webex(api, now)
    elif api.slug == "bitbucket":
        owner, rows = bitbucket(api, text(job["resource"]))
    else:
        owner, rows = dart(api) if api.slug == "dart" else capsule(api)
    if not rows:
        return 0
    identity = hashlib.sha256((api.slug + "/" + owner).encode()).hexdigest()
    for item in rows:
        require(not any(secret in value for value in item.values() for secret in api.secrets))
        item.update(source=api.slug, account=identity)
    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    return publish.publish(folder / (api.slug + ".posfeed"), payload)
