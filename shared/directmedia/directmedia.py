"""Read a bounded channel, Dropbox root listing or Box recent-items snapshot."""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
import hashlib
from http.client import HTTPSConnection
import json
from pathlib import Path
import re
from urllib.parse import urlencode

import publish


HOSTS = {
    "slack-live": "slack.com",
    "discord-live": "discord.com",
    "dropbox-live": "api.dropboxapi.com",
    "box-live": "api.box.com",
}
OAUTH = {"dropbox-live", "box-live"}


def require(ok):
    if not ok:
        raise ValueError("Invalid authorization or response.")


def text(value):
    require(isinstance(value, str) and value.strip() and "\0" not in value)
    return value.strip()


def credential(value):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9._~+/=-]{1,4096}", value))
    return value


def number(value):
    require(isinstance(value, str) and re.fullmatch(r"[1-9][0-9]{0,19}", value))
    return value


def slack_id(value):
    require(isinstance(value, str) and re.fullmatch(r"[A-Z][A-Z0-9]{1,31}", value))
    return value


def items(values, maximum):
    require(isinstance(values, list) and len(values) <= maximum and all(isinstance(v, dict) for v in values))
    return values


def utc(value):
    stamp = datetime.fromisoformat(text(value))
    require(stamp.tzinfo is not None)
    return stamp.astimezone(timezone.utc)


def row(identifier, title, stamp, body):
    title = "".join(c for c in " ".join(text(title).split()) if c.isprintable())
    if len(title.encode()) > 512:
        title = title.encode()[:509].decode(errors="ignore") + "…"
    return dict(id=identifier, title=title, text=text(body),
                timestamp=stamp.isoformat(timespec="seconds").replace("+00:00", "Z"))


class API:
    """Never follow redirects, pagination links or URLs from account data."""

    def __init__(self, job, rotated):
        self.slug = job["id"]
        self.host = HOSTS[self.slug]
        self.headers = {"Accept": "application/json",
                        "User-Agent": "PersonOS-Hub (https://github.com/2049lab/personos-hub, 0.1.0)"}
        if self.slug == "discord-live":
            self.headers["User-Agent"] = "DiscordBot (https://github.com/2049lab/personos-hub, 0.1.0)"
        self.secrets = set()
        if self.slug in OAUTH:
            token = self.refresh(job, rotated)
        else:
            token = credential(job["token"])
            if self.slug == "slack-live":
                require(re.fullmatch(r"xox[bp]-[A-Za-z0-9-]+", token))
        self.secrets.add(token)
        scheme = "Bot " if self.slug == "discord-live" else "Bearer "
        self.headers["Authorization"] = scheme + token

    def request(self, path, *, form=None, body=None, **params):
        headers = self.headers.copy()
        if form is not None:
            body = urlencode(form).encode("ascii")
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        elif body is not None:
            headers["Content-Type"] = "application/json"
        target = path + ("?" + urlencode(params) if params else "")
        with closing(HTTPSConnection(self.host, timeout=10)) as conn:
            conn.request("GET" if body is None else "POST", target, body=body, headers=headers)
            with conn.getresponse() as response:
                require(response.status == 200)
                payload = response.read(publish.MAX_BYTES + 1)
                require(len(payload) <= publish.MAX_BYTES and not response.length)
        data = json.loads(payload.decode(), object_pairs_hook=publish.unique_fields)
        if self.slug == "slack-live":
            require(data["ok"] is True)
        if isinstance(data, dict):
            require("error" not in data and "errors" not in data)
        return data

    def refresh(self, job, rotated):
        form = {"grant_type": "refresh_token", "client_id": credential(job["clientID"]),
                "client_secret": credential(job["clientSecret"]), "refresh_token": credential(job["refreshToken"])}
        self.secrets.update((form["client_id"], form["client_secret"], form["refresh_token"]))
        reply = self.request("/oauth2/token", form=form)
        # A Box refresh invalidates the previous token even if the first data request fails.
        if "refresh_token" in reply:
            new = credential(reply["refresh_token"])
            if new != form["refresh_token"]:
                require(new not in self.secrets and new != reply.get("access_token"))
                rotated(new)
                self.secrets.add(new)
            elif self.slug == "box-live":
                raise ValueError("Expected token rotation.")
        else:
            require(self.slug == "dropbox-live")
        require(reply.get("token_type", "bearer").lower() == "bearer")
        return credential(reply["access_token"])


def slack(api, channel):
    require(slack_id(channel).startswith(("C", "G")))
    me = api.request("/api/auth.test", form={})
    owner = slack_id(me["team_id"]) + "/" + slack_id(me["user_id"])
    room = api.request("/api/conversations.info", channel=channel)["channel"]
    require(room["id"] == channel and not room.get("is_im") and not room.get("is_mpim")
            and (room.get("is_channel") is True or room.get("is_group") is True)
            and room.get("is_member") is not False)
    page = api.request("/api/conversations.history", channel=channel, limit=15)
    rows = []
    for message in items(page["messages"], 15):
        require(message.get("channel", channel) == channel)
        if (message["type"] != "message" or message.get("hidden") or message.get("bot_id")
                or message.get("subtype") not in (None, "me_message", "thread_broadcast", "file_share")
                or not message.get("text", "").strip()):
            continue
        ts = message["ts"]
        require(re.fullmatch(r"[0-9]{1,12}\.[0-9]{1,6}", ts))
        when = datetime.fromtimestamp(int(ts.split(".")[0]), timezone.utc)
        rows.append(row(channel + "/" + ts, "#" + text(room["name"]), when,
                        slack_id(message["user"]) + ": " + text(message["text"])))
    return owner, rows


def discord(api, channel):
    path = "/api/v10/channels/" + number(channel)
    me = api.request("/api/v10/users/@me")
    require(me["bot"] is True)
    room = api.request(path)
    require(room["id"] == channel and type(room["type"]) is int and room["type"] in (0, 5))
    owner = number(me["id"]) + "/" + number(room["guild_id"])
    rows = []
    for message in items(api.request(path + "/messages", limit=100), 100):
        require(message["channel_id"] == channel)
        author = message["author"]
        if (message["type"] not in (0, 19) or author.get("bot") or message.get("webhook_id")
                or not message["content"].strip()):
            continue
        rows.append(row(channel + "/" + number(message["id"]), "#" + text(room["name"]),
                        utc(message["timestamp"]), text(author["username"]) + ": " + text(message["content"])))
    return owner, rows


def dropbox(api):
    owner = text(api.request("/2/users/get_current_account", body=b"null")["account_id"])
    query = {"path": "", "recursive": False, "include_deleted": False, "limit": 500}
    page = api.request("/2/files/list_folder", body=json.dumps(query).encode())
    rows = {}
    seen = set()
    while True:
        for entry in items(page["entries"], 2000):
            if entry[".tag"] != "file":
                continue
            identifier = text(entry["id"])
            name = text(entry["name"])
            require(identifier.startswith("id:") and "/" not in name)
            rows[identifier] = row(identifier, name, utc(entry["server_modified"]), "Dropbox · " + name)
        require(type(page["has_more"]) is bool)
        if not page["has_more"]:
            return owner, sorted(rows.values(), key=lambda r: (r["timestamp"], r["id"]), reverse=True)[:100]
        cursor = text(page["cursor"])
        require(cursor not in seen and len(seen) < 5 and len(cursor) <= 16384)
        seen.add(cursor)
        api.secrets.add(cursor)
        page = api.request("/2/files/list_folder/continue", body=json.dumps({"cursor": cursor}).encode())


def box(api):
    owner = number(api.request("/2.0/users/me", fields="id")["id"])
    recent = api.request("/2.0/recent_items", limit=100)
    rows = []
    actions = {"item_preview": "Previewed", "item_open": "Opened", "item_upload": "Uploaded",
               "item_comment": "Commented on", "item_modify": "Modified"}
    for entry in items(recent["entries"], 100):
        if (entry["type"] != "recent_item" or not entry.get("item") or entry["item"]["type"] != "file"
                or entry["interaction_type"] not in actions):
            continue
        file = entry["item"]
        when = utc(entry["interacted_at"])
        action = entry["interaction_type"]
        identifier = "/".join((number(file["id"]), action, when.isoformat()))
        rows.append(row(identifier, file["name"], when, actions[action] + " " + text(file["name"])))
    return owner, rows


def export(job, rotated):
    folder = Path(job["output"])
    require(folder.is_absolute() and folder.is_dir() and not folder.is_symlink())
    api = API(job, rotated)
    if api.slug in OAUTH:
        owner, rows = dropbox(api) if api.slug == "dropbox-live" else box(api)
    else:
        reader = slack if api.slug == "slack-live" else discord
        owner, rows = reader(api, job["channel"])
    if not rows:
        return 0
    account = hashlib.sha256((api.slug + "/" + owner).encode()).hexdigest()
    for item in rows:
        item.update(source=api.slug, account=account)
        require(not any(secret in value for secret in api.secrets for value in item.values()))
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    return publish.publish(folder / (api.slug + ".posfeed"), data)
