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
from urllib.parse import quote, unquote, urlencode, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mail_cursor
import publish

HOST = "graph.microsoft.com"
FEEDS = {"mail", "calendar", "contacts", "drive", "notes", "todo", "planner", "teams"}
MAIL_FIELDS = "id,subject,from,receivedDateTime"
INBOX_DELTA = "/v1.0/me/mailFolders/inbox/messages/delta"
MAIL_PAGES = 4
FILTER_LIMIT = 5000  # Graph delta-query-messages caps filtered responses at 5,000.


class DeltaExpired(ValueError):
    """Graph needs a new sync round from the last accepted boundary."""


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
        self.inbox_id = None

    def get(self, target):
        self.calls += 1
        check(self.calls <= 24 and target.startswith("/v1.0/me") and len(target) <= 8192)
        headers = {"Authorization": "Bearer " + self.token, "Accept": "application/json",
                   "Prefer": 'IdType="ImmutableId", outlook.timezone="UTC"'}
        delta = "/messages/delta?" in target.lower()
        if delta:
            headers["Prefer"] += ", odata.maxpagesize=100"
        with closing(HTTPSConnection(HOST, timeout=10)) as connection:
            connection.request("GET", target, headers=headers)
            with connection.getresponse() as response:
                if delta and response.status == 410:
                    raise DeltaExpired()
                data = response.read(publish.MAX_BYTES + 1)
                check(len(data) <= publish.MAX_BYTES and not response.length)
                status = response.status
        parsed = json.loads(data, object_pairs_hook=publish.unique_fields)
        check(isinstance(parsed, dict))
        if delta and status in (400, 404, 409) and isinstance(parsed.get("error"), dict):
            if string(parsed["error"]["code"]).lower() in (
                    "syncstatenotfound", "errorsyncstatenotfound", "errorinvalidsyncstatedata", "resyncrequired"):
                raise DeltaExpired()
        check(status == 200 and "error" not in parsed)
        return parsed

    def inbox_link(self, link, more=None):
        """Accept only an opaque token on this account's Inbox delta route."""
        check(isinstance(link, str) and len(link) <= 8192 and re.fullmatch(r"[!-~]+", link) and "#" not in link)
        url = urlsplit(link)
        check(url.scheme == "https" and url.netloc == HOST)
        match = re.fullmatch(r"/v1\.0/me/mailfolders(?:/([^/]+)|\('([^']+)'\))/messages/delta",
                             url.path, re.IGNORECASE | re.ASCII)
        check(match)
        folder = unquote(match[1] or match[2])
        if folder.lower() != "inbox":
            # Outlook may canonicalize the well-known name to the actual folder ID.
            if self.inbox_id is None:
                self.inbox_id = string(self.get("/v1.0/me/mailFolders/inbox?$select=id")["id"])
            check(folder == self.inbox_id)
        key, _, token = url.query.partition("=")
        key = unquote(key).lower()
        check(key in ("$skiptoken", "$deltatoken") and re.fullmatch(r"(?:[A-Za-z0-9._~+=/-]|%[0-9a-fA-F]{2})+", token))
        check(more is None or (key == "$skiptoken") == more)
        return url.path + "?" + url.query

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


def inbox_delta(graph, state, now):
    if state is None:
        state = dict(since=utc((now - timedelta(days=7)).isoformat()), filtered=True, count=0, link=None)
    since, filtered, count, link = state["since"], state["filtered"], state["count"], state["link"]
    check(utc(since) == since and isinstance(filtered, bool) and type(count) is int and 0 <= count < FILTER_LIMIT)
    fields = "id,subject,receivedDateTime" if mail_cursor.subject_only() else MAIL_FIELDS
    params = {"$select": fields, "$orderby": "receivedDateTime desc", "changeType": "created"}
    if filtered:
        params["$filter"] = "receivedDateTime ge " + since
    first = INBOX_DELTA + "?" + urlencode(params)
    target = graph.inbox_link(link) if link is not None else first
    seen, messages = set(), {}
    pages = 0
    while pages < MAIL_PAGES:
        check(target not in seen)
        seen.add(target)
        try:
            page = graph.get(target)
        except DeltaExpired:
            if first in seen:
                raise
            target, count = first, 0
            continue
        pages += 1
        items = page["value"]
        check(isinstance(items, list))
        for item in items:
            check(isinstance(item, dict))
            key = string(item["id"])
            if "@removed" in item or ("isRead" in item and "receivedDateTime" not in item):
                continue
            if utc(item["receivedDateTime"]) >= since:
                messages[key] = item
        more = "@odata.nextLink" in page
        check(more != ("@odata.deltaLink" in page))
        link = page["@odata.nextLink" if more else "@odata.deltaLink"]
        target = graph.inbox_link(link, more)
        check(not more or target not in seen)
        count += len(items)
        if filtered and count >= FILTER_LIMIT:
            # A filtered deltaLink at the cap cannot prove the round is complete.
            # Replay unfiltered, retaining the same local cutoff and immutable IDs.
            filtered, count, link, more = False, 0, None, True
            break
        if not more:
            break
    return messages.values(), dict(since=since, filtered=filtered, count=count if filtered and more else 0,
                                   link=link), more


def entries(graph, feed, now, request, mail=None):
    if feed == "mail":
        if mail is None:
            mail = graph.items("/mailFolders/inbox/messages", MAIL_FIELDS, 50, **{"$orderby": "receivedDateTime desc"})
        for item in mail:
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
    mail = progress = None
    if "mail" in feeds and mail_cursor.enabled():
        mail, progress, more = inbox_delta(graph, mail_cursor.load(output, owner), now)
    for feed in feeds:
        rows = []
        for item, title, when, detail in entries(graph, feed, now, request, mail):
            title = "".join(c for c in (title or "") if unicodedata.category(c) not in ("Cc", "Cf"))
            title = title.strip().encode()[:512].decode(errors="ignore") or feed.title()
            body = title if feed == "mail" and mail_cursor.subject_only() else feed.title() + " · " + string(detail)
            rows.append(dict(source="microsoft-365", account=owner, id=feed + "-" + digest(item["id"]),
                             title=title, text=body, timestamp=utc(when)))
        if rows:
            publish.publish(output / (feed + ".posfeed"), json.dumps(rows, ensure_ascii=False).encode())
    if progress is not None:
        mail_cursor.save(output, owner, progress, more=more)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        collect(json.load(sys.stdin))
    except Exception:
        sys.exit("Microsoft sync failed. Check consent and selected feeds.")
