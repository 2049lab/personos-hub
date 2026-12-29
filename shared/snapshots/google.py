"""Optional one-shot, read-only Google Workspace exporter. See google.md."""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

SCOPES = ("gmail", "calendar")
MAX_ROWS = 2000
MAX_BYTES = 8 * 1024 * 1024
MAX_PAGES = 50
STATE = ".google-grants.json"


class ExportError(Exception):
    """Only fixed messages are safe for scheduler logs."""


def gws(command, **params):
    result = subprocess.run(["gws", *command.split(), "--format", "json", "--params", json.dumps(params)],
                            cwd="/", stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, timeout=30, check=False)
    if result.returncode or len(result.stdout) > MAX_BYTES:
        raise ExportError("gws failed. Check the active account and its read permissions.")
    data = json.loads(result.stdout)
    if not isinstance(data, dict) or "error" in data:
        raise ExportError("Invalid gws response.")
    return data


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def identity(scope, request):
    if scope == "gmail":
        address = request("gmail users getProfile", userId="me", fields="emailAddress")["emailAddress"]
    else:
        item = request("calendar calendarList get", calendarId="primary", fields="id,primary")
        if item.get("primary") is not True:
            raise ExportError("Cannot verify the primary calendar.")
        address = item["id"]
    if not isinstance(address, str) or not re.fullmatch(r"[^\s/@]+@[^\s/@]+", address):
        raise ExportError("Unexpected Google account.")
    return address.casefold()


def account(address):
    return digest("google/" + address.casefold())


@contextmanager
def lock(folder, name):
    fd = os.open(folder / name, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        # A revoke may wait for an atomic rename, never for a network request.
        flags = fcntl.LOCK_EX if name == ".google.lock" else fcntl.LOCK_EX | fcntl.LOCK_NB
        fcntl.flock(fd, flags)
        yield
    finally:
        os.close(fd)


def replace(path, value):
    data = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(data) > MAX_BYTES:
        raise ExportError("Feed too large. Reduce --limit.")
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".pending-", delete=False) as tmp:
        try:
            tmp.write(data)
            tmp.close()
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def grants(folder):
    path = folder / STATE
    if path.is_symlink():
        raise ExportError("Unexpected link in export folder.")
    if not path.exists():
        return {}
    state = json.loads(path.read_bytes())
    if (not isinstance(state, dict) or "account" not in state or set(state) - {"account", *SCOPES}
            or not all(isinstance(v, str) and re.fullmatch("[a-f0-9]{64}", v) for v in state.values())):
        raise ExportError("Invalid local permission record.")
    return state


def authorize(folder, scope, expected):
    """Bind one folder to one account. Revoke by passing None, without contacting gws."""
    if scope not in SCOPES:
        raise ExportError("Unsupported scope.")
    if expected is not None:
        address = identity(scope, gws)
        if address != expected.casefold():
            raise ExportError("Unexpected active account.")
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    with lock(folder, ".google.lock"):
        state = grants(folder)
        if expected is None:
            if state.pop(scope, None):
                replace(folder / STATE, state)
            return
        if not state and any(folder.glob("*.posfeed")):
            raise ExportError("Choose a fresh folder for this account.")
        if state.setdefault("account", account(address)) != account(address):
            raise ExportError("Use a separate export folder for each account.")
        state[scope] = secrets.token_hex(32)
        replace(folder / STATE, state)


def timestamp(value):
    if value.tzinfo is None:
        raise ExportError("Missing event time zone.")
    return value.astimezone(timezone.utc).isoformat(timespec="seconds")


def label(value, fallback):
    if not isinstance(value, str):
        raise ExportError("Invalid label.")
    text = " ".join(value.split())
    text = "".join(c for c in text if c.isprintable()) or fallback
    if len(text.encode()) >= 512:
        return text.encode()[:508].decode(errors="ignore") + "…"
    return text


def mail(request, address, item):
    message = request("gmail users messages get", userId=address, id=item["id"],
                      format="metadata", metadataHeaders=["Subject", "From"],
                      fields="id,internalDate,labelIds,payload(headers(name,value))")
    if message["id"] != item["id"] or not isinstance(message["labelIds"], list):
        raise ExportError("Invalid message response.")
    if "INBOX" not in message["labelIds"]:
        return None
    headers = {h["name"].lower(): h["value"] for h in message["payload"].get("headers", [])}
    when = datetime.fromtimestamp(int(message["internalDate"]) // 1000, timezone.utc)
    return label(headers.get("subject", ""), "(No subject)"), "From: " + label(headers.get("from", ""), "Unknown"), when


def event(item, page):
    if item["status"] == "cancelled":
        return None
    start = item["start"]
    if "dateTime" in start:
        seconds = re.sub(r"(?<=:\d\d)\.\d+(?=[Z+-])", "", start["dateTime"])
        when = datetime.fromisoformat(seconds.replace("Z", "+00:00"))
        detail = "Starts " + timestamp(when)
    else:
        day = date.fromisoformat(start["date"])
        when = datetime.combine(day, datetime.min.time(), ZoneInfo(page["timeZone"]))
        detail = "All day " + day.isoformat()
    return label(item.get("summary", ""), "(Untitled event)"), detail, when


def collect(scope, address, request, limit):
    if scope == "gmail":
        command, key = "gmail users messages list", "messages"
        params = dict(userId=address, labelIds=["INBOX"], includeSpamTrash=False,
                      fields="messages(id),nextPageToken,resultSizeEstimate")
    else:
        command, key = "calendar events list", "items"
        now = datetime.now(timezone.utc)
        params = dict(calendarId=address, singleEvents=True, showDeleted=False, orderBy="startTime",
                      timeMin=timestamp(now), timeMax=timestamp(now + timedelta(days=14)),
                      fields="timeZone,nextPageToken,items(id,status,summary,start(date,dateTime))")
    rows, tokens, identifiers = [], set(), set()
    for _ in range(MAX_PAGES):
        params["maxResults"] = min(100, limit - len(identifiers))
        page = request(command, **params)
        # An empty Google result may omit its repeated field.
        items = page.get(key, [])
        empty = page.get("resultSizeEstimate") == 0 if scope == "gmail" else bool(page.get("timeZone"))
        if (not isinstance(items, list) or len(items) > params["maxResults"]
                or (key not in page and not empty and "nextPageToken" not in page)):
            raise ExportError("Incomplete page.")
        for item in items:
            identifier = item["id"]
            if not isinstance(identifier, str) or not identifier or identifier in identifiers:
                raise ExportError("Invalid or repeated item.")
            identifiers.add(identifier)
            fields = mail(request, address, item) if scope == "gmail" else event(item, page)
            if fields is not None:
                title, text, when = fields
                rows.append(dict(source="gmail" if scope == "gmail" else "google-calendar",
                                 account=account(address), id=digest(identifier), title=title,
                                 text=text, timestamp=timestamp(when)))
        if "nextPageToken" not in page:
            return rows, False
        token = page["nextPageToken"]
        if not isinstance(token, str) or not token or token in tokens:
            raise ExportError("Invalid or repeated page token.")
        if len(identifiers) == limit:
            return rows, True
        tokens.add(token)
        params["pageToken"] = token
    raise ExportError("Too many pages. Reduce --limit.")


def export(folder, scope, limit):
    if scope not in SCOPES or not 1 <= limit <= MAX_ROWS:
        raise ExportError("Choose a supported scope and a limit from 1 to 2000.")
    with lock(folder, "." + scope + ".running"):
        state = grants(folder)

        def check():
            current = grants(folder)
            if not state.get(scope) or any(current.get(k) != state[k] for k in ("account", scope)):
                raise ExportError("Local permission is missing or changed.")

        def request(command, **params):
            check()
            return gws(command, **params)

        address = identity(scope, request)
        if account(address) != state["account"]:
            raise ExportError("Active account changed.")
        rows, limited = collect(scope, address, request, limit)
        if identity(scope, request) != address:
            raise ExportError("Active account changed.")
        with lock(folder, ".google.lock"):
            check()
            replace(folder / (scope + ".posfeed"), rows)
        return len(rows), limited


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("grant", "run", "revoke"))
    parser.add_argument("scope", choices=SCOPES)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--account", help="Expected primary email for grant only")
    parser.add_argument("--limit", type=int, default=50, help="Items per run (1–2000)")
    args = parser.parse_args()
    if (args.action == "grant") != (args.account is not None):
        parser.error("--account is required for grant only")
    try:
        if args.folder.is_symlink():
            raise ExportError("Choose a private directory without symlinks.")
        if args.action == "run":
            count, more = export(args.folder, args.scope, args.limit)
            print(f"{args.scope} window: {count} rows" + (" (item limit reached, more available)" if more else ""))
        else:
            authorize(args.folder, args.scope, args.account)
    except ExportError as problem:
        sys.exit(str(problem))
    except (OSError, ValueError, AttributeError, KeyError, TypeError, OverflowError, subprocess.SubprocessError):
        sys.exit("Google export failed. Check the CLI, account, permissions and output folder.")


if __name__ == "__main__":
    main()
