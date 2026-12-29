"""Read the signed-in V2EX member's latest reply and mention headers."""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
from http.client import HTTPSConnection
import json
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish

HOST = "www.v2ex.com"
TOPIC = re.compile(r"(?:https://(?:www\.)?v2ex\.com)?/t/([1-9][0-9]{0,17})(?:[?#].*)?", re.I)


def require(valid):
    if not valid:
        raise ValueError("Invalid V2EX grant or response.")


def number(value):
    require(type(value) is int and 0 < value < 2 ** 63)
    return value


def get(path, token):
    # Fixed origin, no redirects, retries, cookies or URL credentials.
    with closing(HTTPSConnection(HOST, timeout=12)) as client:
        client.request("GET", path, headers={"Accept": "application/json", "Authorization": "Bearer " + token,
                                             "User-Agent": "PersonOS-Hub (https://github.com/2049lab/personos-hub)"})
        with client.getresponse() as response:
            require(response.status == 200)
            remaining = response.getheader("X-Rate-Limit-Remaining")
            if path == "/api/v2/member" and remaining is not None:
                require(int(remaining) > 0)
            raw = response.read(publish.MAX_BYTES + 1)
            require(len(raw) <= publish.MAX_BYTES and not response.length)
    body = json.loads(raw.decode(), object_pairs_hook=publish.unique_fields)
    require(isinstance(body, dict) and body.get("success") is True and "error" not in body)
    return body["result"]


class Header(HTMLParser):
    """Keep action words outside anchors separate from user-controlled topic titles."""

    def __init__(self):
        super().__init__()
        self.link = None
        self.topics = []
        self.words = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            require(self.link is None)
            match = TOPIC.fullmatch(dict(attrs).get("href") or "")
            self.link = match.group(1) if match else ""
            if self.link:
                self.topics.append((self.link, []))

    def handle_data(self, text):
        if self.link:
            self.topics[-1][1].append(text)
        elif self.link is None:
            self.words.append(text)

    def handle_endtag(self, tag):
        if tag == "a":
            self.link = None


def summary(html, token):
    require(isinstance(html, str) and len(html) <= 16384)
    header = Header()
    header.feed(html)
    header.close()
    if header.link is not None or len(header.topics) != 1:
        return None
    action = " ".join("".join(header.words).casefold().split())
    reply = re.search(r"回[复覆]了?你|\breplied to you\b", action)
    mention = re.search(r"提(?:到|及)了?你|\bmentioned you\b", action)
    if bool(reply) == bool(mention):
        return None
    topic, parts = header.topics[0]
    title = " ".join("".join(parts).split())
    # Drop link-shaped or credential-like titles. Never copy href attributes, usernames or payloads.
    if (not title or not title.isprintable() or token in title
            or re.search(r"[:/%@#=\\<>]|\?\S|\b(?:bearer|token|password|secret)\b", title, re.I)):
        title = "主题 " + topic
    title = title.encode()[:400].decode(errors="ignore")
    label = "V2EX · " + ("回复" if reply else "提及") + " · " + title
    return label, label + "\nhttps://www.v2ex.com/t/" + topic


def collect(job):
    folder = Path(job["output"])
    token = job["token"]
    require(job["id"] == "v2ex" and folder.is_absolute() and not folder.is_symlink() and folder.is_dir())
    require(isinstance(token, str) and re.fullmatch(r"[A-Za-z0-9._~+/=-]{8,4096}", token))
    member = get("/api/v2/member", token)
    require(isinstance(member, dict))
    owner = number(member["id"])
    account = sha256(f"v2ex/{owner}".encode()).hexdigest()
    page = get("/api/v2/notifications", token)
    require(isinstance(page, list) and len(page) <= 100)
    records = {}
    for item in page:
        require(isinstance(item, dict) and number(item.get("for_member_id")) == owner)
        key = number(item.get("id"))
        instant = number(item.get("created"))
        require(instant <= 253402300799)
        content = summary(item.get("text"), token)
        if content is None:
            continue
        title, text = content
        stamp = datetime.fromtimestamp(instant, timezone.utc).isoformat().replace("+00:00", "Z")
        row = dict(id=str(key), source="v2ex", account=account, timestamp=stamp, title=title, text=text)
        require(records.setdefault(key, row) == row)
    if records:
        rows = sorted(records.values(), key=lambda row: (row["timestamp"], int(row["id"])), reverse=True)
        data = json.dumps(rows, ensure_ascii=False).encode()
        require(token.encode() not in data)
        publish.publish(folder / "v2ex.posfeed", data)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        payload = sys.stdin.buffer.read(12289)
        require(len(payload) <= 12288)
        collect(json.loads(payload, object_pairs_hook=publish.unique_fields))
    except Exception:
        sys.exit("V2EX notifications were not collected. Check your token and API quota.")
