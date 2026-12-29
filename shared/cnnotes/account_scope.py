"""Take one bounded snapshot of the authenticated user's own writing activity."""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from http.client import HTTPSConnection
import json
import re
from urllib.parse import urlencode, urlsplit

import publish


def require(condition):
    if not condition:
        raise ValueError("Check the account, scope or service response.")


def identifier(value):
    require(type(value) in (int, str) and re.fullmatch(r"[1-9][0-9]{0,18}", str(value)))
    return str(value)


def plain(value, limit):
    require(isinstance(value, str))
    return "".join(c for c in " ".join(value.split()) if c.isprintable()).strip()[:limit]


def get(host, path, headers, **params):
    url = path + ("?" + urlencode(params) if params else "")
    with closing(HTTPSConnection(host, timeout=12)) as conn:
        conn.request("GET", url, headers={"User-Agent": "PersonOS-Hub (https://github.com/2049lab/personos-hub)",
                                          "Accept": "application/json", **headers})
        with conn.getresponse() as response:
            require(response.status == 200)
            body = response.read(publish.MAX_BYTES + 1)
            require(len(body) <= publish.MAX_BYTES and not response.length)
    data = json.loads(body.decode("utf-8"), object_pairs_hook=publish.unique_fields)
    require(isinstance(data, dict) and "error" not in data and not data.get("errors"))
    return data


def yuque(token, account, now):
    """book_id is the explicit selection. user_id can be a team, so test last_editor_id."""
    book = identifier(account)
    headers = {"X-Auth-Token": token}
    profile = get("www.yuque.com", "/api/v2/user", headers)
    owner = identifier(profile["data"]["id"])
    start = now - timedelta(days=7)
    page = get("www.yuque.com", f"/api/v2/repos/{book}/docs", headers, limit=100, offset=0,
               deleted="false", changed_at_gte=start.isoformat(timespec="milliseconds").replace("+00:00", "Z"))
    documents = page["data"]
    require(isinstance(documents, list) and len(documents) <= 100)
    rows = []
    for doc in documents:
        require(identifier(doc["book_id"]) == book)
        if doc.get("deleted_at") or doc["type"] != "Doc" or str(doc["status"]) != "1":
            continue
        if identifier(doc["last_editor_id"]) != owner:
            continue
        stamp = datetime.fromisoformat(doc["content_updated_at"])
        require(stamp.tzinfo is not None)
        if not start <= stamp <= now:
            continue
        title = plain(doc["title"], 120)
        if title:
            rows.append(dict(id=identifier(doc["id"]), title=title, text="语雀文档更新 · " + title,
                             timestamp=stamp.astimezone(timezone.utc).isoformat(timespec="seconds")))
    return owner + "/" + book, rows


PATHS = {
    "answer": r"/(?:question/[0-9]+/)?answer/([0-9]+)",
    "question": r"/question/([0-9]+)",
    "article": r"/p/([0-9]+)",
    "pin": r"/pin/([0-9]+)",
    "zvideo": r"/zvideo/([0-9]+)",
}


def zhihu(token, account, now):
    """Omit X-OAuth-Token to request only the caller's own publications."""
    require(isinstance(account, str) and account.isprintable() and 1 <= len(account.strip()) <= 128)
    headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json",
               "X-Request-Timestamp": str(int(now.timestamp()))}
    # A second call can consume paid credit. Do not automatically follow NextOffset.
    page = get("developer.zhihu.com", "/api/v1/user/contents", headers,
               ContentType="all", Limit=50, Offset=0, SortField="ts", SortOrder="desc")
    require(type(page["Code"]) is int and page["Code"] == 0)
    items = page["Data"]["Items"]
    require(isinstance(items, list) and len(items) <= 50)
    rows = []
    for item in items:
        kind = item["ContentType"]
        link = urlsplit(item["Url"])
        require(link.scheme == "https" and link.netloc in {"www.zhihu.com", "zhihu.com", "zhuanlan.zhihu.com"})
        match = re.fullmatch(PATHS[kind], link.path.rstrip("/"))
        require(match and type(item["CreatedAt"]) is int and item["CreatedAt"] > 0)
        stamp = datetime.fromtimestamp(item["CreatedAt"], timezone.utc)
        summary = plain(item["Summary"], 512)
        title = plain(item["Title"], 120) or summary[:120]
        if title:
            url = f"https://{link.netloc}{link.path}"
            rows.append(dict(id=kind + "-" + identifier(match[1]), title=title,
                             text="\n".join(part for part in (title, summary, url) if part),
                             timestamp=stamp.isoformat(timespec="seconds")))
    return account.strip(), rows


def flomo(token, account, now):
    # Only the flomo ZIP ships this transport.
    import flomo_notes

    require(isinstance(account, str) and account.isprintable() and 1 <= len(account.strip()) <= 128)
    return account.strip(), flomo_notes.recent(token, now)


READERS = {"yuque": yuque, "zhihu": zhihu, "flomo": flomo}


def export(slug, folder, token, account):
    require(isinstance(token, str) and re.fullmatch(r"[!-~]{1,4096}", token))
    owner, rows = READERS[slug](token, account, datetime.now(timezone.utc))
    if not rows:
        return 0
    scope = sha256(f"{slug}/{owner}".encode()).hexdigest()
    for row in rows:
        row.update(source=slug, account=scope)
    payload = json.dumps(rows, ensure_ascii=False).encode()
    require(token.encode() not in payload)
    return publish.publish(folder / f"{slug}.posfeed", payload)
