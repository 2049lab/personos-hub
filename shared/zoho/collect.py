"""One Zoho Self Client refresh for the personal feeds selected on the Mac."""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from http.client import HTTPSConnection
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish

SCOPES = {
    "mail": {"ZohoMail.accounts.READ", "ZohoMail.folders.READ", "ZohoMail.messages.READ"},
    "tasks": {"ZohoMail.tasks.READ"},
    "notes": {"ZohoMail.notes.READ"},
    "calendar": {"ZohoCalendar.calendar.READ", "ZohoCalendar.event.READ"},
}
AUTH = "accounts.zoho.com"
MAIL = "mail.zoho.com"
CALENDAR = "calendar.zoho.com"


def check(condition):
    if not condition:
        raise ValueError("Invalid connection or Zoho response.")


def text(value):
    check(isinstance(value, str) and value.strip() and "\0" not in value)
    return value.strip()


def credential(value):
    check(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9._~+/=-]{1,4096}", value))
    return value


def number(value):
    check(re.fullmatch(r"[1-9][0-9]{0,30}", str(value)))
    return str(value)


def items(value, maximum):
    check(isinstance(value, list) and len(value) <= maximum and all(isinstance(v, dict) for v in value))
    return value


def utc(value):
    check(value.tzinfo is not None)
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def epoch(value):
    return datetime.fromtimestamp(int(number(value)) / 1000, timezone.utc)


def request(host, path, *, token=None, form=None, **params):
    """Only a form POST to Accounts or authenticated reads on two fixed origins."""
    headers = {"Accept": "application/json", "User-Agent": "PersonOS-Hub (https://github.com/2049lab/personos-hub)"}
    if form is not None:
        check(host == AUTH and path == "/oauth/v2/token" and not params and token is None)
        method, body = "POST", urlencode(form).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    else:
        check(host in (MAIL, CALENDAR) and path.startswith("/api/"))
        method, body = "GET", None
        headers["Authorization"] = "Zoho-oauthtoken " + credential(token)
        if params:
            path += "?" + urlencode(params)
    maximum = 65536 if host == AUTH else publish.MAX_BYTES
    with closing(HTTPSConnection(host, timeout=10)) as conn:
        conn.request(method, path, body=body, headers=headers)
        with conn.getresponse() as response:
            check(response.status == 200)
            payload = response.read(maximum + 1)
            check(len(payload) <= maximum and not response.length)
    result = json.loads(payload.decode(), object_pairs_hook=publish.unique_fields)
    check(isinstance(result, dict) and "error" not in result and not result.get("errors"))
    if host == MAIL:
        check(result["status"]["code"] == 200)
        return result["data"]
    return result


def refresh(grant, feeds):
    response = request(AUTH, "/oauth/v2/token", form={
        "grant_type": "refresh_token",
        "client_id": credential(grant["clientID"]),
        "client_secret": credential(grant["clientSecret"]),
        "refresh_token": credential(grant["refreshToken"]),
    })
    # Never use a domain supplied in the response as a request target.
    if "api_domain" in response:
        check(response["api_domain"] in {"https://www.zohoapis.com", "https://api.zoho.com",
                                         "https://mail.zoho.com", "https://calendar.zoho.com"})
    if "scope" in response:
        granted = set(re.split(r"[\s,]+", text(response["scope"])))
        for feed in feeds:
            check(all(scope in granted or scope.removesuffix("READ") + "ALL" in granted for scope in SCOPES[feed]))
    return credential(response["access_token"])


def inbox(token, now):
    accounts = request(MAIL, "/api/accounts", token=token)
    account, = [number(v["accountId"]) for v in items(accounts, 100) if v["type"] == "ZOHO_ACCOUNT"]
    prefix = f"/api/accounts/{account}"
    folders = request(MAIL, prefix + "/folders", token=token)
    # Custom folders can also have folderType "Inbox". Prefer the exact system path.
    candidates = [v for v in items(folders, 5000) if v["folderType"] == "Inbox"]
    matches = [v for v in candidates if v.get("path") == "/Inbox"]
    if not matches:
        matches = [v for v in candidates if "path" not in v and v.get("folderName", "Inbox") == "Inbox"]
    check(len(matches) == 1)
    folder = number(matches[0]["folderId"])
    messages = request(MAIL, prefix + "/messages/view", token=token, folderId=folder,
                       limit=50, start=1, sortBy="date", sortorder="false", threadedMails="false")
    for entry in items(messages, 50):
        check(number(entry["folderId"]) == folder)
        yield (account + "/" + number(entry["messageId"]), entry.get("subject") or "Zoho Mail",
               epoch(entry["receivedTime"]), text(entry["fromAddress"]))


def tasks(token, now):
    data = request(MAIL, "/api/tasks/me", token=token, limit=100)
    for entry in items(data["tasks"], 100):
        detail = [text(entry["status"])]
        if entry.get("dueDate"):
            detail.append(text(entry["dueDate"]))
        if entry.get("description"):
            detail.append(text(entry["description"]))
        yield (number(entry["namespaceId"]) + "/" + number(entry["id"]), entry["title"],
               datetime.fromisoformat(text(entry["modifiedTime"])), "\n".join(detail))


def notes(token, now):
    data = request(MAIL, "/api/notes/me", token=token, limit=50, isPrev="false")
    for entry in items(data["list"], 50):
        if not entry.get("content") and not entry.get("title"):
            continue
        yield (number(entry["namespaceId"]) + "/" + number(entry["entityId"]), entry.get("title") or "Zoho Notes",
               epoch(entry["modifiedTime"]), entry.get("content") or entry["title"])


def local_time(value, zone):
    instant = datetime.fromisoformat(text(value))
    return instant if instant.tzinfo else instant.replace(tzinfo=zone)


def events(token, now):
    result = request(CALENDAR, "/api/v1/calendars", token=token, category="own")
    calendar, = [v for v in items(result["calendars"], 1000) if v.get("isdefault") is True and v["privilege"] == "owner"]
    uid = text(calendar["uid"])
    check(re.fullmatch(r"[A-Za-z0-9_-]{1,256}={0,2}", uid))
    zone = ZoneInfo(text(calendar["timezone"]))
    day = now.astimezone(zone).date()
    window = {"start": (day - timedelta(days=7)).strftime("%Y%m%d"),
              "end": (day + timedelta(days=14)).strftime("%Y%m%d")}
    page = request(CALENDAR, f"/api/v1/calendars/{uid}/events", token=token,
                   range=json.dumps(window, separators=(",", ":")), byinstance="true")
    for event in items(page["events"], 2000):
        check(event["caluid"] == uid)
        dates = event.get("dateandtime") or event
        tz = ZoneInfo(text(dates["timezone"])) if dates.get("timezone") else zone
        start, end = local_time(dates["start"], tz), local_time(dates["end"], tz)
        check(end >= start)
        # One event UID can cover multiple recurring instances.
        key = uid + "/" + text(event["uid"]) + "/" + utc(start)
        yield key, event.get("title") or "Zoho Calendar", start, utc(start) + " – " + utc(end)


READERS = {"mail": inbox, "tasks": tasks, "notes": notes, "calendar": events}


def collect(grant):
    check(grant["id"] == "zoho-office")
    feeds = text(grant["feeds"]).split(",")
    check(len(feeds) == len(set(feeds)) and set(feeds) <= SCOPES.keys())
    folder = Path(grant["output"])
    check(folder.is_absolute() and not folder.is_symlink() and folder.is_dir())
    account = sha256(("zoho/" + text(grant["account"])).encode()).hexdigest()
    now = datetime.now(timezone.utc)
    token = refresh(grant, feeds)
    secrets = [token, grant["clientID"], grant["clientSecret"], grant["refreshToken"]]
    batches = {}
    for feed in feeds:
        rows = []
        for identity, name, when, detail in READERS[feed](token, now):
            title = "".join(c for c in " ".join(text(name).split()) if c.isprintable())
            rows.append(dict(source="zoho" + feed, account=account, id=sha256(identity.encode()).hexdigest(),
                             title=title.encode()[:512].decode(errors="ignore"), timestamp=utc(when), text=text(detail)))
        if rows:
            payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
            check(not any(secret.encode() in payload for secret in secrets))
            publish.batch(payload)
            batches[feed] = payload
    for feed, payload in batches.items():
        publish.publish(folder / (feed + ".posfeed"), payload)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        collect(json.load(sys.stdin))
    except Exception:
        sys.exit("Zoho sync failed. Check credentials and selected read permissions.")
