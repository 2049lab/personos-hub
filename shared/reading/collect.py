"""Read one Keychain grant and stage a bounded snapshot for the local host."""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from http.client import HTTPSConnection
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlencode, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish


LIMIT = 50
PAPER_TYPES = (
    "book", "bookSection", "conferencePaper", "journalArticle", "magazineArticle",
    "newspaperArticle", "preprint", "report", "thesis", "webpage",
)


def require(valid):
    if not valid:
        raise ValueError("Invalid account or reading service response.")


def identifier(value):
    if type(value) is int:
        require(value > 0)
        return str(value)
    require(isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", value))
    return value


def objects(value, limit=LIMIT):
    require(isinstance(value, list) and len(value) <= limit and all(isinstance(v, dict) for v in value))
    return value


def clean(value):
    if value is None:
        return ""
    require(isinstance(value, str) and "\0" not in value)
    text = "".join(c for c in " ".join(value.split()) if c.isprintable())
    # Bookmark services sometimes use the raw URL as a missing title.
    if text.lower().startswith(("https://", "http://")) and " " not in text:
        return link(text)
    return text


def link(raw):
    """Discard private schemes, credentials and URL parameters. Never open saved links."""
    if not isinstance(raw, str) or "\\" in raw or any(c.isspace() for c in raw):
        return ""
    try:
        url = urlsplit(raw)
        if url.scheme in {"https", "http"} and url.hostname and url.username is None:
            return url._replace(query="", fragment="").geturl()
    except ValueError:
        pass
    return ""


def record(key, title, timestamp, *parts):
    if type(timestamp) is int:
        require(timestamp > 0)
        when = datetime.fromtimestamp(timestamp, timezone.utc)
    else:
        when = datetime.fromisoformat(timestamp)
        require(when.tzinfo is not None)
    stamp = when.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    title = clean(title)
    require(title)
    if len(title.encode()) > 512:
        title = title.encode()[:509].decode(errors="ignore") + "…"
    body = "\n".join(filter(None, map(clean, parts)))
    return dict(id=identifier(key), title=title, text=body or title, timestamp=stamp)


def instapaper(get):
    owner = identifier(get("/api/2/me")["id"])
    page = get("/api/2/bookmarks", section="home", limit=LIMIT)
    records = []
    for item in objects(page["bookmarks"]):
        url = link(item.get("url"))
        if not url or item.get("private_source") or item.get("archived") or item.get("folder_id"):
            continue
        progress = item.get("progress") or {}
        percent = progress.get("percentage")
        status = ""
        if percent is not None:
            require(type(percent) in (int, float) and 0 <= percent <= 1)
            status = f"Reading progress: {percent:.1%}"
        records.append(record(item["id"], item.get("title") or url, item["time"],
                              url, item.get("author"), status))
    return owner, records


def zotero(get):
    info = get("/keys/current")
    owner = identifier(info["userID"])
    require(re.fullmatch(r"[1-9][0-9]*", owner) and info["access"]["user"]["library"] is True)
    page = get(f"/users/{owner}/items/top", itemType=" || ".join(PAPER_TYPES),
               sort="dateModified", direction="desc", limit=LIMIT)
    records = []
    for item in objects(page):
        library, data = item["library"], item["data"]
        require(library["type"] == "user" and identifier(library["id"]) == owner)
        if data["itemType"] not in PAPER_TYPES or data.get("parentItem") or data.get("deleted"):
            continue
        require(data["key"] == item["key"])
        tags = " ".join("#" + clean(tag["tag"]) for tag in objects(data.get("tags", []), 1000))
        records.append(record(item["key"], data.get("title") or data["itemType"], data["dateModified"],
                              item.get("meta", {}).get("creatorSummary"), data.get("publicationTitle"),
                              data.get("date"), data.get("DOI"), tags, data.get("abstractNote")))
    return owner, records


def miniflux(get):
    owner = identifier(get("/v1/me")["id"])
    page = get("/v1/entries", starred="true", order="changed_at", direction="desc", limit=LIMIT)
    records = []
    for item in objects(page["entries"]):
        require(identifier(item["user_id"]) == owner)
        if item["starred"] is not True or item["status"] not in {"read", "unread"}:
            continue
        feed = item.get("feed") or {}
        if "user_id" in feed:
            require(identifier(feed["user_id"]) == owner)
        url = link(item.get("url"))
        records.append(record(item["id"], item.get("title") or url or "Miniflux", item["changed_at"],
                              feed.get("title"), item.get("author"), item["status"], url))
    return owner, records


def karakeep(get):
    owner = identifier(get("/api/v1/users/me")["id"])
    page = get("/api/v1/bookmarks", archived="false", sortOrder="desc", includeContent="false", limit=LIMIT)
    records = []
    for item in objects(page["bookmarks"]):
        require(identifier(item["userId"]) == owner)
        content = item["content"]
        if item["archived"] is not False or content["type"] != "link":
            continue
        url = link(content.get("url"))
        if not url:
            continue
        tags = " ".join("#" + clean(tag["name"]) for tag in objects(item["tags"], 1000)
                        if tag["attachedBy"] == "human")
        records.append(record(item["id"], item.get("title") or content.get("title") or url,
                              item["createdAt"], url, tags))
    return owner, records


SERVICES = {
    "instapaper": ("www.instapaper.com", instapaper),
    "zotero": ("api.zotero.org", zotero),
    "miniflux": ("reader.miniflux.app", miniflux),
    "karakeep": ("cloud.karakeep.com", karakeep),
}


def export(slug, folder, token):
    host, reader = SERVICES[slug]
    require(folder.is_absolute() and folder.is_dir() and not folder.is_symlink())
    require(isinstance(token, str) and re.fullmatch(r"[a-zA-Z0-9._~+/=-]{1,4096}", token))
    headers = {"Accept": "application/json", "User-Agent": "PersonOS-Hub (https://github.com/2049lab/personos-hub)"}
    if slug == "zotero":
        headers.update({"Zotero-API-Version": "3", "Zotero-API-Key": token})
    elif slug == "miniflux":
        headers["X-Auth-Token"] = token
    else:
        headers["Authorization"] = "Bearer " + token

    def get(path, **params):
        # The only variable path component is the verified numeric Zotero user ID.
        target = path + ("?" + urlencode(params) if params else "")
        with closing(HTTPSConnection(host, timeout=10)) as client:
            client.request("GET", target, headers=headers)
            with client.getresponse() as reply:
                require(reply.status == 200)
                raw = reply.read(publish.MAX_BYTES + 1)
        require(len(raw) <= publish.MAX_BYTES)
        return json.loads(raw.decode("utf-8"), object_pairs_hook=publish.unique_fields)

    owner, rows = reader(get)
    if not rows:
        return 0
    scope = sha256(f"{slug}/{owner}".encode()).hexdigest()
    for row in rows:
        row.update(source=slug, account=scope)
    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    require(token.encode() not in payload)
    return publish.publish(folder / f"{slug}.posfeed", payload)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        grant = json.load(sys.stdin)
        export(grant["id"], Path(grant["output"]), grant["token"])
    except Exception:
        sys.exit("The scheduled reading collection did not complete.")
