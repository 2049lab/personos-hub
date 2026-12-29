"""Query one fixed loopback endpoint. Ignore echoed parameters and never visit saved URLs."""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from http.client import HTTPConnection
import json
import re
import unicodedata
from urllib.parse import quote, unquote, urlsplit

from publish import unique_fields


ENDPOINT = "/api/unrdist?date=last7&fields=idx,title,url,create,tags&token="
MAX_REPLY = 8 * 1024 * 1024
MAX_ITEMS = 150
PRIVATE_PATH = re.compile(
    r"(?:^|/)(?:account|admin|api|auth|callback|confirm|download|invite|login|logout|mail|oauth2?|"
    r"private|profile|reset|session|settings|share|signin|signup|token|verify)(?:[-./_]|$)|"
    r"[a-z0-9]{24,}|[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}", re.I)
URL_TEXT = re.compile(r"://|(?:[?&][^ ]*=)|(?:token|password|signature|session)=", re.I)


def require(condition):
    if not condition:
        raise ValueError("Invalid local read-later response or grant.")


def request(token):
    # The API takes the token in the URL. Do not use an environment proxy or follow a redirect.
    with closing(HTTPConnection("127.0.0.1", 7026, timeout=10)) as connection:
        connection.request("GET", ENDPOINT + quote(token, safe=""), headers={"Accept": "application/json"})
        response = connection.getresponse()
        require(response.status == 200)
        raw = response.read(MAX_REPLY + 1)
        require(len(raw) <= MAX_REPLY and not response.length)
    result = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields)
    if result == []:
        return []
    require(isinstance(result, dict) and result.get("status", 200) == 200 and "error" not in result)
    items = result["data"]
    require(isinstance(items, list) and type(result["total"]) is int and result["total"] == len(items))
    require(result.get("query", {}).get("date", "last7") == "last7")
    return items


def public_link(raw):
    """Keep web origins and ordinary article paths. Local targets and userinfo are ineligible."""
    if not isinstance(raw, str) or len(raw) > 8192 or "\\" in raw or any(
            not char.isprintable() or char.isspace() for char in raw):
        return ""
    try:
        url = urlsplit(raw)
        if (url.scheme not in ("https", "http") or url.username is not None or not url.hostname
                or url.port not in (None, 443 if url.scheme == "https" else 80)):
            return ""
        host = url.hostname.rstrip(".").encode("idna").decode().lower()
        labels = host.split(".")
        if (len(host) > 253 or len(labels) < 2 or not re.match("[a-z]", labels[-1])
                or host.endswith((".localhost", ".internal", ".local", ".lan", ".home", ".home.arpa", ".onion"))
                or not all(re.fullmatch("[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in labels)):
            return ""
        origin = url.scheme + "://" + host
        path = unquote(url.path, errors="strict")
        if (len(path.encode()) > 512 or not path.isprintable() or PRIVATE_PATH.search(path)
                or any(part in (".", "..") for part in path.split("/"))
                or not re.fullmatch(r"[/\w.~+-]*", path)):
            return origin
        return origin + quote(path, safe="/-._~+")
    except (ValueError, UnicodeError):
        return ""


def label(value, size):
    if not value:
        return ""
    require(isinstance(value, str))
    # SimpRead may use the entire original URL as a fallback title.
    if URL_TEXT.search(unquote(value)):
        return ""
    value = "".join(" " if unicodedata.category(c) in ("Cc", "Cf") else c for c in value)
    return " ".join(value.split()).encode()[:size].decode(errors="ignore").strip()


def created(raw):
    require(isinstance(raw, str) and len(raw) <= 32)
    for fmt in ("%Y年%m月%d日 %H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(raw.strip(), fmt)
        except ValueError:
            continue
    raise ValueError("Unsupported save time.")


def recent(account, token, now=None):
    require(isinstance(account, str) and account.isprintable() and 0 < len(account.strip()) <= 128)
    require(isinstance(token, str) and token.isprintable() and token == token.strip() and 0 < len(token) <= 2048)
    owner = sha256(("simpread\0" + unicodedata.normalize("NFC", account.strip())).encode()).hexdigest()
    items = request(token)
    current = now or datetime.now()
    start = current.date() - timedelta(days=6)
    records = {}
    for item in items:
        require(isinstance(item, dict))
        stamp = created(item["create"])
        if stamp.date() < start or stamp > current:
            continue
        index = item["idx"]
        require(type(index) in (int, str) and re.fullmatch("[0-9]{1,20}", str(index)))
        link = public_link(item["url"])
        if not link:
            continue
        title = label(item.get("title"), 512) or link.encode()[:512].decode()
        tags = item.get("tags") or []
        require(isinstance(tags, list))
        names = [label(tag, 100) for tag in tags[:20]]
        lines = [title]
        if title != link:
            lines.append(link)
        if any(names):
            lines.append(" ".join("#" + name for name in names if name))
        text = "\n".join(lines)
        require(token not in text and token not in unquote(text))
        # Include the original wall time so that a reused numerical slot cannot overwrite a prior save.
        key = sha256(f"{int(index)}/{stamp.isoformat()}".encode()).hexdigest()
        row = dict(source="simpread", account=owner, id=key, title=title, text=text,
                   timestamp=stamp.astimezone(timezone.utc).isoformat(timespec="seconds"))
        require(key not in records or records[key] == row)
        records[key] = row
    return sorted(records.values(), key=lambda row: (row["timestamp"], row["id"]), reverse=True)[:MAX_ITEMS]
