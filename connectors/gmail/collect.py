"""Read Gmail inbox headers and propose a checkpoint for each committed feed."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent))
import google
import mail_cursor

DAY = 86400
BATCH = 20


class GmailError(Exception):
    def __init__(self, code, metadata_only=False):
        super().__init__("Gmail request failed.")
        self.code = code
        self.metadata_only = metadata_only


def gws(method, **params):
    result = subprocess.run(["gws", "gmail", "users", *method.split(), "--format", "json",
                             "--params", json.dumps(params)], cwd="/", stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=12, check=False)
    if len(result.stdout) > google.MAX_BYTES:
        raise ValueError("Oversized Gmail response.")
    data = json.loads(result.stdout)
    if not isinstance(data, dict):
        raise ValueError("Invalid Gmail response.")
    if result.returncode or "error" in data:
        error = data.get("error", {})
        message = str(error.get("message", "")).lower()
        raise GmailError(error.get("code"), "metadata" in message and "scope" in message)
    return data


def history_id(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,20}", value):
        raise ValueError("Invalid Gmail history ID.")
    return value


def profile(address):
    result = gws("getProfile", userId="me", fields="emailAddress,historyId")
    if result["emailAddress"].casefold() != address:
        raise ValueError("Unexpected Gmail account.")
    return history_id(result["historyId"])


def items(data, key):
    values = data.get(key, [])
    if not isinstance(values, list):
        raise ValueError("Invalid Gmail page.")
    return values


def identifier(message):
    value = message["id"]
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", value):
        raise ValueError("Invalid message ID.")
    return value


def inbox(address, state):
    params = dict(userId=address, maxResults=BATCH, labelIds=["INBOX"], includeSpamTrash=False,
                  fields="messages(id),nextPageToken,resultSizeEstimate")
    if "page" in state:
        params["pageToken"] = state["page"]
    if not state.get("metadata"):
        params["q"] = f'after:{state["after"] - 1} before:{state["checked"] + 1}'
    try:
        page = gws("messages list", **params)
    except GmailError as error:
        # gmail.metadata grants support label filters but no search query.
        if not error.metadata_only or "q" not in params or "pageToken" in params:
            raise
        state["metadata"] = True
        del params["q"]
        page = gws("messages list", **params)
    if ("messages" not in page and "nextPageToken" not in page and page.get("resultSizeEstimate") != 0):
        raise ValueError("Incomplete Gmail result.")
    return page, {identifier(msg): True for msg in items(page, "messages")}


def history(address, state):
    params = dict(userId=address, startHistoryId=state["historyId"], maxResults=BATCH,
                  historyTypes=["messageAdded", "labelAdded"],
                  fields="historyId,nextPageToken,history(id,messagesAdded(message(id,labelIds)),"
                         "labelsAdded(message(id),labelIds))")
    if "page" in state:
        params["pageToken"] = state["page"]
    page = gws("history list", **params)
    end = int(history_id(page["historyId"]))
    if end < int(state["historyId"]):
        raise ValueError("Gmail history moved backwards.")
    candidates = {}
    for change in items(page, "history"):
        change_id = int(history_id(change["id"]))
        if not int(state["historyId"]) < change_id <= end:
            raise ValueError("Invalid history range.")
        if change_id > int(state["through"]):
            page.pop("nextPageToken", None)
            break
        if not ("messagesAdded" in change or "labelsAdded" in change):
            raise ValueError("Incomplete Gmail change.")
        for entry in items(change, "messagesAdded"):
            message = entry["message"]
            if "labelIds" not in message:
                candidates.setdefault(identifier(message), False)
            elif "INBOX" in items(message, "labelIds"):
                candidates[identifier(message)] = True
        for entry in items(change, "labelsAdded"):
            if "labelIds" not in entry:
                raise ValueError("Incomplete label change.")
            if "INBOX" in items(entry, "labelIds"):
                candidates[identifier(entry["message"])] = True
    if end > int(state["through"]):
        page["historyId"] = state["through"]
    return page, candidates


def read_message(address, key, entered, state):
    params = dict(userId=address, id=key)
    try:
        if not entered:
            # Some history entries only identify a message. Check its labels before reading headers.
            labels = gws("messages get", **params, format="minimal", fields="id,labelIds")
            if labels["id"] != key:
                raise ValueError("Unexpected Gmail message.")
            if "INBOX" not in items(labels, "labelIds"):
                return None, False
        requested = ["Subject"] if mail_cursor.subject_only() else ["Subject", "From"]
        data = gws("messages get", **params, format="metadata", metadataHeaders=requested,
                   fields="id,internalDate,payload(headers(name,value))")
    except GmailError as error:
        if error.code == 404:  # Permanently deleted since listing.
            return None, False
        raise
    if identifier(data) != key:
        raise ValueError("Unexpected Gmail message.")
    received = int(data["internalDate"]) // 1000
    if "after" in state and received < state["after"]:
        return None, True
    headers = {h["name"].lower(): h["value"] for h in items(data["payload"], "headers")}
    title = google.label(headers.get("subject", ""), "(No subject)")
    detail = title if mail_cursor.subject_only() else "From: " + google.label(headers.get("from", ""), "Unknown")
    # Let Google select the account without persisting an email address or assuming browser slot zero.
    # An inbox message can be archived after arrival. All Mail still resolves its immutable ID.
    target = "https://mail.google.com/mail/#all/" + key
    link = "https://accounts.google.com/AccountChooser?" + urlencode({"continue": target})
    row = dict(source="gmail", account=google.account(address), id=google.digest(key),
               title=title, text=detail + "\n" + link,
               timestamp=google.timestamp(datetime.fromtimestamp(received, timezone.utc)))
    return row, False


def fetch_page(address, state, head, now):
    try:
        return inbox(address, state) if "after" in state else history(address, state)
    except GmailError as error:
        if "after" not in state and error.code == 404:
            # Freeze both ends before enumerating the inbox. Replay new arrivals from this head.
            lower = state["checked"] - DAY
            state.clear()
            state.update(historyId=head, checked=now, after=lower)
            return inbox(address, state)
        if "page" in state and error.code == 400:
            for name in ("page", "offset", "prefix"):
                state.pop(name, None)
            return fetch_page(address, state, head, now)
        raise


def batch(address, state, head, now, deadline):
    if state is None:
        state = dict(historyId=head, checked=now, after=now - 7 * DAY)
    history_id(state["historyId"])
    if type(state["checked"]) is not int or state["checked"] <= 0:
        raise ValueError("Invalid Gmail checkpoint.")
    if "after" not in state:
        # Keep one fixed upper bound across pages, even when more messages arrive during replay.
        state.setdefault("through", head)
        state.setdefault("started", now)
        if int(history_id(state["through"])) < int(state["historyId"]):
            raise ValueError("Invalid history boundary.")
    page, candidates = fetch_page(address, state, head, now)
    token = page.get("nextPageToken")
    if "nextPageToken" in page and (not isinstance(token, str) or not token or token == state.get("page")):
        raise ValueError("Invalid Gmail page token.")

    # One history record can cover many messages. Skip a previously saved prefix only if unchanged.
    entries = list(candidates.items())
    offset = state.pop("offset", 0)
    prefix = state.pop("prefix", None)
    if offset and (offset > len(entries) or google.digest(json.dumps(entries[:offset])) != prefix):
        offset = 0
    rows = []
    for index, (key, entered) in enumerate(entries[offset:], offset):
        if index > offset and (index - offset >= BATCH or time.monotonic() >= deadline):
            state.update(offset=index, prefix=google.digest(json.dumps(entries[:index])))
            return rows, state, True
        row, older = read_message(address, key, entered, state)
        if row:
            rows.append(row)
        if older and state.get("metadata"):
            # Without server-side search Gmail returns the most recent inbox messages first.
            token = None
            break
    if token:
        state["page"] = token
        return rows, state, True
    if "after" in state:
        return rows, dict(historyId=state["historyId"], checked=state["checked"]), False
    return rows, dict(historyId=page["historyId"], checked=state["started"]), False


def collect(job):
    folder = Path(job["output"])
    address = job["account"].casefold()
    if (job["id"] != "gmail" or not folder.is_absolute() or folder.is_symlink()
            or not folder.is_dir() or not re.fullmatch(r"[^\s/@]+@[^\s/@]+", address)):
        raise ValueError("Invalid Gmail job.")
    if not mail_cursor.enabled():
        google.authorize(folder, "gmail", address)
        google.export(folder, "gmail", 50)
        return
    owner = google.account(address)
    state = mail_cursor.load(folder, owner)
    now, deadline = int(time.time()), time.monotonic() + 65
    head = profile(address)
    rows, state, more = batch(address, state, head, now, deadline)
    current = profile(address)
    if rows:
        google.replace(folder / "gmail.posfeed", rows)
    mail_cursor.save(folder, owner, state, more=more or int(current) > int(state["historyId"]))


if __name__ == "__main__":
    os.umask(0o077)
    try:
        collect(json.load(sys.stdin))
    except Exception:
        sys.exit("The scheduled Gmail collection did not complete.")
