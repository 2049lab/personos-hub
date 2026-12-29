"""Read one bounded page of posts written by the authenticated person."""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
from http.client import HTTPSConnection
import json
import re
from urllib.parse import urlencode

import publish


def require(condition):
    if not condition:
        raise ValueError("Check the connection or publishing service response.")


def identifier(value):
    require(type(value) in (int, str) and re.fullmatch(r"[1-9][0-9]{0,31}", str(value)))
    return str(value)


def items(page, limit):
    require(isinstance(page, list) and len(page) <= limit and all(isinstance(v, dict) for v in page))
    return page


class PlainText(HTMLParser):
    """Preserve paragraph boundaries without saving attributes, embeds or fetching links."""

    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style", "iframe", "template"}:
            self.hidden += 1
        if tag in {"br", "p", "li", "div", "blockquote"}:
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in {"script", "style", "iframe", "template"}:
            self.hidden = max(0, self.hidden - 1)
        if tag in {"p", "li", "div", "blockquote"}:
            self.parts.append(" ")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def plain(value, *, html=False):
    require(isinstance(value, str) and len(value) <= 65536)
    if html:
        parser = PlainText()
        parser.feed(value)
        parser.close()
        value = "".join(parser.parts)
    return "".join(c for c in " ".join(value.split()) if c.isprintable()).strip()


def row(key, timestamp, title, *details):
    stamp = datetime.fromisoformat(timestamp)
    require(stamp.tzinfo is not None)
    summary = "\n".join(part for part in details if part) or title
    require(summary)
    return dict(id=key, timestamp=stamp.astimezone(timezone.utc).isoformat(timespec="seconds"),
                title=(title or summary)[:100], text=summary[:2048])


class Reader:
    """Only fixed API origins receive the token. HTTPSConnection does not follow redirects."""

    def __init__(self, slug, token):
        require(slug in SERVICES and isinstance(token, str) and re.fullmatch(r"[!-~]{1,4096}", token))
        self.host, self.read = SERVICES[slug]
        self.headers = {"User-Agent": "PersonOS-Hub (https://github.com/2049lab/personos-hub)"}
        if slug == "devto":
            self.headers.update({"Accept": "application/vnd.forem.api-v1+json", "api-key": token})
        else:
            self.headers.update({"Accept": "application/json", "Authorization": "Bearer " + token})

    def get(self, path, *, public=False, **params):
        target = path + ("?" + urlencode(params) if params else "")
        headers = {k: v for k, v in self.headers.items() if not public or k in {"Accept", "User-Agent"}}
        with closing(HTTPSConnection(self.host, timeout=10)) as connection:
            connection.request("GET", target, headers=headers)
            with connection.getresponse() as response:
                require(response.status == 200)
                body = response.read(publish.MAX_BYTES + 1)
                require(len(body) <= publish.MAX_BYTES and not response.length)
        value = json.loads(body.decode("utf-8"), object_pairs_hook=publish.unique_fields)
        if isinstance(value, dict):
            require("error" not in value and not value.get("errors"))
        return value


def articles(api):
    profile = api.get("/api/users/me")
    owner = identifier(profile["id"])
    username = profile["username"]
    require(isinstance(username, str) and username.strip())
    rows = []
    for article in items(api.get("/api/articles/me/published", page=1, per_page=30), 30):
        # The Forem v1 article schema includes a username but may omit the numeric user id.
        user = article["user"]
        if (user["username"] != username or "id" in user and identifier(user["id"]) != owner
                or not article.get("published_at") or article.get("published", True) is not True):
            continue
        title = plain(article["title"])
        tags = article.get("tag_list") or []
        if isinstance(tags, str):
            tags = tags.split(",")
        require(isinstance(tags, list) and len(tags) <= 32)
        keywords = " ".join("#" + plain(tag)[:64] for tag in tags if tag)
        rows.append(row(identifier(article["id"]), article["published_at"], title,
                        title, plain(article.get("description") or "")[:1024], keywords))
    return owner, rows


def statuses(api):
    owner = identifier(api.get("/api/v1/accounts/verify_credentials")["id"])
    # A bearer on this endpoint requires read:statuses and can return private posts.
    page = api.get(f"/api/v1/accounts/{owner}/statuses", public=True, limit=40,
                   exclude_reblogs="true", exclude_replies="true")
    rows = []
    for status in items(page, 40):
        if (identifier(status["account"]["id"]) != owner or status["visibility"] != "public"
                or status["reblog"] is not None or status["in_reply_to_id"] is not None
                or status.get("in_reply_to_account_id") is not None or status.get("quote") is not None
                or status.get("sensitive") is not False or status.get("spoiler_text")):
            continue
        content = plain(status["content"], html=True)
        if content:
            rows.append(row(identifier(status["id"]), status["created_at"], content, content))
    return owner, rows


def blogs(api):
    profile = api.get("/rest/v1.1/me", fields="ID,token_site_id")
    owner = identifier(profile["ID"])
    target = profile.get("token_site_id")
    site = identifier(target) if target not in (None, 0, "0") else None
    page = api.get("/rest/v1.1/me/posts", author=owner, status="publish", type="post", number=20,
                   fields="ID,site_ID,author,type,status,has_password,date,title,excerpt",
                   **({"sites": site} if site else {}))
    rows = []
    for post in items(page["posts"], 20):
        site_id = identifier(post["site_ID"])
        if (site and site_id != site or identifier(post["author"]["ID"]) != owner
                or post["type"] != "post" or post["status"] != "publish" or post.get("has_password") is not False):
            continue
        title = plain(post["title"], html=True)
        excerpt = plain(post.get("excerpt") or "", html=True)
        if title or excerpt:
            rows.append(row(site_id + "-" + identifier(post["ID"]), post["date"], title, title, excerpt))
    return owner, rows


SERVICES = {
    "devto": ("dev.to", articles),
    "mastodon": ("mastodon.social", statuses),
    "wordpress": ("public-api.wordpress.com", blogs),
}


def export(slug, folder, token):
    api = Reader(slug, token)
    owner, rows = api.read(api)
    if not rows:
        return 0
    account = sha256(f"{slug}/{owner}".encode()).hexdigest()
    for record in rows:
        record.update(source=slug, account=account)
        require(all(token not in field for field in record.values()))
    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    require(token.encode() not in payload)
    return publish.publish(folder / f"{slug}.posfeed", payload)
