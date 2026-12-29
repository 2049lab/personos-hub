"""Selected Microsoft Graph feeds. Only the Mac holds the renewable credential."""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timedelta, timezone
import hashlib
from html.parser import HTMLParser
import re
from http.client import HTTPSConnection
import json
import os
from pathlib import Path
import sys
import unicodedata
from urllib.parse import quote, urlencode, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish

HOST = "graph.microsoft.com"
FEEDS = {"mail", "calendar", "contacts", "drive", "notes", "todo", "planner", "teams"}


def check(ok):
    if not ok:
        raise ValueError("Invalid Microsoft response or grant.")


def string(value):
    check(isinstance(value, str) and value.strip() and "\0" not in value)
    return value.strip()


def digest(value):
    return hashlib.sha256(string(value).encode()).hexdigest()


class Graph:
    def __init__(self, token):
        self.token = string(token)
        self.calls = 0

    def get(self, target):
        self.calls += 1
        check(self.calls <= 24 and target.startswith("/v1.0/me") and len(target) <= 8192)
        headers = {"Authorization": "Bearer " + self.token, "Accept": "application/json",
                   "Prefer": 'IdType="ImmutableId", outlook.timezone="UTC"'}
        with closing(HTTPSConnection(HOST, timeout=10)) as connection:
            connection.request("GET", target, headers=headers)
            with connection.getresponse() as response:
                check(response.status == 200)
                data = response.read(publish.MAX_BYTES + 1)
                check(len(data) <= publish.MAX_BYTES and not response.length)
        parsed = json.loads(data, object_pairs_hook=publish.unique_fields)
        check(isinstance(parsed, dict) and "error" not in parsed)
        return parsed

    def items(self, path, fields, limit=100, **params):
        if fields:
            params["$select"] = fields
        if not path.startswith("/planner/"):
            params["$top"] = limit
        target = "/v1.0/me" + path + "?" + urlencode(params)
        seen = set()
        result = []
        while True:
            check(target not in seen)
            seen.add(target)
            page = self.get(target)
            rows = page["value"]
            check(isinstance(rows, list) and all(isinstance(row, dict) for row in rows))
            result.extend(rows)
            if len(result) >= limit or "@odata.nextLink" not in page:
                return result[:limit]
            link = urlsplit(string(page["@odata.nextLink"]))
            check(link.scheme == "https" and link.netloc == HOST and link.path == "/v1.0/me" + path
                  and not link.fragment and link.query)
            target = link.path + "?" + link.query


def utc(value):
    if isinstance(value, dict):
        check(value["timeZone"] in ("UTC", "Etc/UTC"))
        dt = datetime.fromisoformat(string(value["dateTime"]))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = datetime.fromisoformat(string(value))
    check(dt.tzinfo is not None)
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


class MessageText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        if tag in ("p", "div", "br"):
            self.parts.append("\n")


def entries(graph, feed, now, request):
    if feed == "mail":
        for item in graph.items("/mailFolders/inbox/messages", "id,subject,from,receivedDateTime", 50,
                                **{"$orderby": "receivedDateTime desc"}):
            sender = (item.get("from") or {}).get("emailAddress", {}).get("name") or "Inbox"
            yield item, item.get("subject"), item["receivedDateTime"], sender
    elif feed == "calendar":
        for item in graph.items("/calendarView", "id,subject,start,end,isCancelled",
                                startDateTime=now.isoformat(), endDateTime=(now + timedelta(days=14)).isoformat(),
                                **{"$orderby": "start/dateTime"}):
            yield item, item.get("subject"), item["start"], "Cancelled" if item.get("isCancelled") else utc(item["end"])
    elif feed == "teams":
        channel = string(request["channel"])
        check(re.fullmatch("[A-Za-z0-9_.:@=-]{3,512}", channel) and channel not in (".", ".."))
        path = "/chats/" + quote(channel, safe="") + "/messages"
        for item in graph.items(path, None, 50):
            check(item["chatId"] == channel)
            if item["messageType"] != "message" or item.get("deletedDateTime"):
                continue
            content = item["body"]["content"]
            if item["body"]["contentType"] == "html":
                parser = MessageText()
                parser.feed(content)
                parser.close()
                content = "".join(parser.parts)
            if content and content.strip():
                sender = ((item.get("from") or {}).get("user") or {}).get("displayName") or "Teams"
                yield dict(item, id=channel + "/" + string(item["id"])), sender, item["createdDateTime"], content
    elif feed == "todo":
        lists = graph.items("/todo/lists", "id,wellknownListName")
        default, = [v for v in lists if v.get("wellknownListName") == "defaultList"]
        key = quote(string(default["id"]), safe="")
        for item in graph.items(f"/todo/lists/{key}/tasks", "id,title,status,lastModifiedDateTime"):
            yield item, item["title"], item["lastModifiedDateTime"], string(item["status"])
    elif feed == "planner":
        for item in graph.items("/planner/tasks", "id,title,createdDateTime,percentComplete"):
            percent = item["percentComplete"]
            check(type(percent) is int and 0 <= percent <= 100)
            yield item, item["title"], item["createdDateTime"], f"{percent}%"
    else:
        path, title = {"notes": ("/onenote/pages", "title"), "contacts": ("/contacts", "displayName"),
                       "drive": ("/drive/root/children", "name")}[feed]
        fields = f"id,{title},lastModifiedDateTime" + (",file" if feed == "drive" else "")
        for item in graph.items(path, fields, 50 if feed == "notes" else 100):
            if feed == "drive" and not isinstance(item.get("file"), dict):
                continue
            yield item, item.get(title), item["lastModifiedDateTime"], utc(item["lastModifiedDateTime"])


def collect(request):
    check(request["id"] == "microsoft-365")
    feeds = string(request["feeds"]).split(",")
    check(len(feeds) == len(set(feeds)) and set(feeds) <= FEEDS)
    graph = Graph(request["token"])
    owner = digest(graph.get("/v1.0/me?$select=id")["id"])
    check(owner == request["account"])
    output = Path(request["output"])
    now = datetime.now(timezone.utc).replace(microsecond=0)
    for feed in feeds:
        rows = []
        for item, title, when, detail in entries(graph, feed, now, request):
            title = "".join(c for c in (title or "") if unicodedata.category(c) not in ("Cc", "Cf"))
            title = title.strip().encode()[:512].decode(errors="ignore") or feed.title()
            rows.append(dict(source="microsoft-365", account=owner, id=feed + "-" + digest(item["id"]),
                             title=title, text=feed.title() + " · " + string(detail), timestamp=utc(when)))
        if rows:
            publish.publish(output / (feed + ".posfeed"), json.dumps(rows, ensure_ascii=False).encode())


if __name__ == "__main__":
    os.umask(0o077)
    try:
        collect(json.load(sys.stdin))
    except Exception:
        sys.exit("Microsoft sync failed. Check consent and selected feeds.")
