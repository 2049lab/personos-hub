"""Bounded read-only snapshots of personal activity, bookmarks and reading."""
from __future__ import annotations

from contextlib import closing
from datetime import date, datetime, time, timedelta, timezone
from hashlib import sha256
from http.client import HTTPSConnection
import json
import re
from urllib.parse import quote_plus, urlencode, urlsplit
from zoneinfo import ZoneInfo

import publish


class PersonalError(ValueError):
    """Messages must never include URLs, upstream bodies or credentials."""


def require(condition):
    if not condition:
        raise PersonalError("Invalid connection or service response.")


def text(value):
    require(isinstance(value, str) and value.strip() and "\0" not in value)
    return value.strip()


def key(value):
    value = str(value) if type(value) is int and value > 0 else text(value)
    require(re.fullmatch(r"[A-Za-z0-9_-]{1,256}", value))
    return value


def items(value, maximum):
    require(isinstance(value, list) and len(value) <= maximum and all(isinstance(v, dict) for v in value))
    return value


def utc(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(text(value))
    require(isinstance(value, datetime) and value.tzinfo is not None)
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def link(value):
    """Never visit a collected URL. Drop credentials, query strings and fragments."""
    if not value:
        return None
    url = urlsplit(text(value))
    if url.scheme not in {"http", "https"} or not url.hostname or url.username is not None or "\\" in url.netloc:
        return None
    return url._replace(query="", fragment="").geturl()


def record(identifier, title, when, *parts):
    title = "".join(c for c in " ".join(text(title).split()) if c.isprintable())
    if len(title.encode()) > 512:
        title = title.encode()[:509].decode(errors="ignore") + "…"
    body = "\n".join(text(p) for p in parts if p and (not isinstance(p, str) or p.strip()))
    return dict(id=identifier, title=title, timestamp=utc(when), text=body or title)


class API:
    """HTTPSConnection makes one direct request, never a redirect or pagination URL."""

    def __init__(self, slug, token, account):
        self.host, self.reader = SERVICES[slug]
        self.slug = slug
        self.headers = {"Accept": "application/json", "User-Agent": "PersonOS-Hub (https://github.com/2049lab/personos-hub)"}
        self.params = {}
        self.secrets = [token]
        self.owner = None
        if slug in {"readwise", "readwisereader", "linkhut", "wakatime"}:
            self.owner = text(account)
        if slug == "pinboard":
            require(re.fullmatch(r"[A-Za-z0-9_.-]{1,128}:[A-Za-z0-9_-]{6,256}", token))
            self.owner, secret = token.split(":")
            self.secrets.extend([secret, quote_plus(token)])
            self.params = dict(auth_token=token, format="json")
        else:
            require(re.fullmatch(r"[A-Za-z0-9._~+/=-]{1,4096}", token))
            if slug == "pushbullet":
                self.headers["Access-Token"] = token
            else:
                scheme = "Token" if slug in {"readwise", "readwisereader", "exist"} else "Bearer"
                self.headers["Authorization"] = scheme + " " + token

    def get(self, path, **params):
        query = urlencode(self.params | params)
        target = path + ("?" + query if query else "")
        with closing(HTTPSConnection(self.host, timeout=10)) as conn:
            conn.request("GET", target, headers=self.headers)
            with conn.getresponse() as response:
                require(response.status == 200)
                body = response.read(publish.MAX_BYTES + 1)
                require(len(body) <= publish.MAX_BYTES and not response.length)
        result = json.loads(body.decode(), object_pairs_hook=publish.unique_fields)
        if isinstance(result, dict):
            require("error" not in result and not result.get("errors"))
        return result


def bookmarks(api):
    page = api.get("/v1/posts/recent", count=50)
    if page.get("user") is not None and api.slug == "pinboard":
        require(page["user"] == api.owner)
    rows = []
    for entry in items(page["posts"], 50):
        url = link(entry["href"])
        if url:
            rows.append(record(key(entry["hash"]), entry.get("description") or url, entry["time"],
                               url, entry.get("tags") or entry.get("tag"), entry.get("extended")))
    return api.owner, rows


def pushes(api):
    owner = key(api.get("/v2/users/me")["iden"])
    page = api.get("/v2/pushes", active="true", limit=50)
    rows = []
    for push in items(page["pushes"], 50):
        if (push.get("active") is not True or push.get("direction") != "self"
                or push.get("type") not in {"note", "link"} or push.get("encrypted")
                or push.get("sender_iden") != owner or push.get("receiver_iden") != owner):
            continue
        require(type(push["created"]) in (float, int) and push["created"] > 0)
        when = datetime.fromtimestamp(push["created"], timezone.utc)
        url = link(push.get("url")) if push["type"] == "link" else None
        if url or push.get("title") or push.get("body"):
            rows.append(record(key(push["iden"]), push.get("title") or "Pushbullet", when, url, push.get("body")))
    return owner, rows


def expenses(api):
    owner = key(api.get("/api/v3.0/get_current_user")["user"]["id"])
    page = api.get("/api/v3.0/get_expenses", limit=50)
    rows = []
    for entry in items(page["expenses"], 50):
        if entry.get("deleted_at"):
            continue
        mine = [v for v in items(entry["users"], 2000) if key(v["user_id"]) == owner]
        if not mine:
            continue
        share, = mine
        paid, owed = text(share["paid_share"]), text(share["owed_share"])
        currency = text(entry["currency_code"])
        require(re.fullmatch("[A-Z]{3}", currency))
        require(all(re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value) for value in (paid, owed)))
        if not any(digit in paid + owed for digit in "123456789"):
            continue
        rows.append(record(key(entry["id"]), entry["description"], entry["date"],
                           f"Paid {paid} {currency}", f"My share {owed} {currency}"))
    return owner, rows


def orders(api):
    owner = key(api.get("/v3/users/me/")["id"])
    page = api.get(f"/v3/users/{owner}/orders/", expand="event")
    rows = []
    for order in items(page["orders"], 200):
        event = order.get("event") or {}
        if event:
            require(key(event["id"]) == key(order["event_id"]))
        name = (event.get("name") or {}).get("text") or "Eventbrite " + key(order["event_id"])
        start = (event.get("start") or {}).get("utc")
        rows.append(record(key(order["id"]), name, order["created"], order["status"], utc(start) if start else None))
    return owner, rows


def daily_metrics(api):
    profile = api.get("/api/2/accounts/profile/")
    zone = ZoneInfo(text(profile["timezone"]))
    labels = {"steps": "Steps", "sleep": "Sleep (min)", "mood": "Mood"}
    page = api.get("/api/2/attributes/with-values/", attributes=",".join(labels), days=7)
    rows = []
    for attr in items(page["results"], len(labels)):
        field = attr["name"]
        if field not in labels or attr["template"] != field:
            continue
        for point in items(attr["values"], 7):
            value = point["value"]
            if value is None:
                continue
            require(type(value) is int)
            day = date.fromisoformat(point["date"])
            when = datetime.combine(day, time.min, zone)
            rows.append(record(f"{field}/{day}", labels[field], when, f"{day} · {labels[field]} {value}"))
    return text(profile["username"]), rows


def seconds(value):
    require(type(value) in (float, int) and 0 <= value <= 90000)
    return f"{round(value)} s"


def coding(api):
    page = api.get("/api/v1/users/current/summaries", range="Last 7 Days")
    rows = []
    for day in items(page["data"], 7):
        duration = day["grand_total"]["total_seconds"]
        total = seconds(duration)
        if duration:
            interval = day["range"]
            languages = [text(v["name"]) + " · " + seconds(v["total_seconds"]) for v in items(day["languages"], 500)]
            identifier = date.fromisoformat(interval["date"]).isoformat()
            rows.append(record(identifier, "WakaTime · " + identifier, interval["start"], total, *languages))
    return api.owner, rows


def collections(api):
    user = api.get("/api/whoami-v2")
    owner = key(user["id"])
    require(user["type"] == "user")
    page = api.get("/api/collections", owner=key(user["name"]), sort="lastModified", limit=20)
    rows = []
    for group in items(page, 20):
        if group["owner"]["type"] != "user" or key(group["owner"]["_id"]) != owner:
            continue
        slug = text(group["slug"])
        require(slug.startswith(user["name"] + "/"))
        # The title portion can change. Only the final ObjectId identifies the collection.
        identifier = slug.rsplit("-", 1)[-1]
        require(re.fullmatch("[0-9a-f]{24}", identifier))
        entries = [text(v["type"]) + " · " + text(v["id"]) for v in items(group["items"], 2000)]
        rows.append(record(identifier, group["title"], group["lastUpdated"], group.get("description"), *entries))
    return owner, rows


def reading(api):
    since = utc(datetime.now(timezone.utc) - timedelta(days=7))
    rows = []
    if api.slug == "readwise":
        page = api.get("/api/v2/highlights/", updated__gt=since, page_size=100)
        for v in items(page["results"], 100):
            tags = ["#" + text(item["name"]) for item in items(v.get("tags", []), 500)]
            rows.append(record(key(v["id"]), "Readwise · " + text(v["text"]), v.get("highlighted_at") or v["created_at"],
                               v["text"], v.get("note"), " ".join(tags), link(v.get("readwise_url"))))
    else:
        page = api.get("/api/v3/list/", category="article", updatedAfter=since, limit=100)
        for v in items(page["results"], 100):
            if v["category"] != "article" or v["location"] not in {"new", "later", "shortlist", "archive"}:
                continue
            rows.append(record(key(v["id"]), v.get("title") or "Reader", v.get("saved_at") or v["created_at"],
                               link(v.get("source_url")), v.get("author"), v["location"], v.get("notes")))
    return api.owner, rows


SERVICES = {
    "eventbrite": ("www.eventbriteapi.com", orders),
    "exist": ("exist.io", daily_metrics),
    "huggingface": ("huggingface.co", collections),
    "linkhut": ("api.ln.ht", bookmarks),
    "pinboard": ("api.pinboard.in", bookmarks),
    "pushbullet": ("api.pushbullet.com", pushes),
    "readwise": ("readwise.io", reading),
    "readwisereader": ("readwise.io", reading),
    "splitwise": ("secure.splitwise.com", expenses),
    "wakatime": ("api.wakatime.com", coding),
}


def export(slug, folder, token, account=None):
    """One host grant, one fresh staging folder and one atomic snapshot."""
    api = API(slug, token, account)
    owner, rows = api.reader(api)
    if not rows:
        return 0
    scope = sha256((slug + "/" + owner).encode()).hexdigest()
    for row in rows:
        row.update(source=slug, account=scope)
    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    require(not any(secret.encode() in payload for secret in api.secrets))
    return publish.publish(folder / f"{slug}.posfeed", payload)
