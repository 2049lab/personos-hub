"""Read my assignments, my pages, one design's comments or one table's recent rows."""
from __future__ import annotations

import base64
from contextlib import closing
from datetime import datetime, timezone
import hashlib
from http.client import HTTPSConnection
import json
import math
from pathlib import Path
import re
from urllib.parse import urlencode

import publish


HOSTS = {"jira": "api.atlassian.com", "confluence": "api.atlassian.com",
         "figma": "api.figma.com", "airtable": "api.airtable.com"}


def require(ok):
    if not ok:
        raise ValueError("Invalid authorization or response.")


def text(value):
    require(isinstance(value, str) and value.strip() and "\0" not in value)
    return value.strip()


def key(value, pattern=r"[A-Za-z0-9_:-]{1,180}"):
    require(isinstance(value, str) and re.fullmatch(pattern, value))
    return value


def items(value, maximum):
    require(isinstance(value, list) and len(value) <= maximum and all(isinstance(v, dict) for v in value))
    return value


def utc(value):
    when = datetime.fromisoformat(text(value))
    require(when.tzinfo is not None)
    return when.astimezone(timezone.utc)


def row(identifier, title, body, when):
    title = "".join(c for c in " ".join(text(title).split()) if c.isprintable())
    if len(title.encode()) > 512:
        title = title.encode()[:509].decode(errors="ignore") + "…"
    return dict(id=identifier, title=title, text=text(body),
                timestamp=when.isoformat(timespec="seconds").replace("+00:00", "Z"))


class API:
    """Build paths locally. No redirects, server-provided next links or user-defined origins."""

    def __init__(self, job):
        self.slug = job["id"]
        self.host = HOSTS[self.slug]
        token = key(job["token"], r"[A-Za-z0-9._~+/=-]{1,4096}")
        self.secrets = {token}
        self.headers = {"Accept": "application/json", "User-Agent": "PersonOS-Hub (https://github.com/2049lab/personos-hub)"}
        self.prefix = ""
        if self.slug in ("jira", "confluence"):
            self.resource = key(job["resource"], r"(?i)[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}").lower()
            email = key(job["account"], r"[^\s:@\x00-\x1f]{1,128}@[A-Za-z0-9.-]{1,253}")
            encoded = base64.b64encode((email + ":" + token).encode()).decode("ascii")
            self.headers["Authorization"] = "Basic " + encoded
            self.secrets.update((email, encoded))
            self.prefix = f"/ex/{self.slug}/{self.resource}"
        elif self.slug == "figma":
            self.resource = key(job["resource"], r"[A-Za-z0-9_-]{1,128}")
            self.headers["X-Figma-Token"] = token
        else:
            self.resource = key(job["resource"], r"app[A-Za-z0-9]{14}")
            self.table = key(job["range"], r"tbl[A-Za-z0-9]{14}")
            self.headers["Authorization"] = "Bearer " + token

    def get(self, path, **params):
        target = self.prefix + path + ("?" + urlencode(params) if params else "")
        with closing(HTTPSConnection(self.host, timeout=10)) as conn:
            conn.request("GET", target, headers=self.headers)
            with conn.getresponse() as response:
                require(response.status == 200)
                payload = response.read(publish.MAX_BYTES + 1)
                require(len(payload) <= publish.MAX_BYTES and not response.length)
        data = json.loads(payload.decode(), object_pairs_hook=publish.unique_fields)
        require(isinstance(data, dict) and not data.get("error") and not data.get("err")
                and not data.get("errorMessages") and not data.get("errors"))
        return data


def jira(api):
    user = key(api.get("/rest/api/3/myself")["accountId"])
    page = api.get("/rest/api/3/search/jql", jql="assignee = currentUser() ORDER BY updated DESC",
                   fields="summary,status,assignee,updated", maxResults=50)
    rows = []
    for issue in items(page["issues"], 50):
        fields = issue["fields"]
        if (fields.get("assignee") or {}).get("accountId") != user:
            continue
        label = key(issue["key"]) + " · " + text(fields["summary"])
        rows.append(row(key(issue["id"]), label, label + "\n" + text(fields["status"]["name"]), utc(fields["updated"])))
    return api.resource + "/" + user, rows


def confluence(api):
    user = key(api.get("/wiki/rest/api/user/current")["accountId"])
    page = api.get("/wiki/rest/api/search", cql="type = page AND creator = currentUser() ORDER BY lastmodified DESC",
                   expand="content.history", limit=25, includeArchivedSpaces="false")
    rows = []
    for result in items(page["results"], 25):
        content = result["content"]
        if content["type"] != "page" or content["status"] != "current":
            continue
        creator = content.get("history", {}).get("createdBy", {}).get("accountId")
        if creator is not None and creator != user:
            continue
        title = text(content["title"])
        snippet = result.get("excerpt") or ""
        require(isinstance(snippet, str))
        rows.append(row(key(content["id"]), title, title + "\n" + snippet[:2000], utc(result["lastModified"])))
    return api.resource + "/" + user, rows


def figma(api):
    user = key(api.get("/v1/me")["id"])
    page = api.get(f"/v1/files/{api.resource}/comments")
    comments = items(page["comments"], 10000)
    require(all(c["file_key"] == api.resource for c in comments))
    rows = []
    for comment in sorted(comments, key=lambda c: utc(c["created_at"]), reverse=True)[:100]:
        if not comment.get("message", "").strip():
            continue
        kind = "Reply" if comment.get("parent_id") else "Comment"
        label = kind + " · " + text(comment["user"]["handle"])
        body = text(comment["message"])
        if comment.get("resolved_at"):
            body += "\nResolved"
        rows.append(row(api.resource + "/" + key(comment["id"]), label, body, utc(comment["created_at"])))
    return user, rows


def fields_for_record(fields):
    require(isinstance(fields, dict))
    lines = []
    for name, value in sorted(fields.items()):
        if isinstance(value, str) and value.strip():
            data = text(value)
        elif isinstance(value, bool) or type(value) in (int, float) and math.isfinite(value):
            data = str(value)
        else:
            continue
        lines.append(text(name)[:128] + ": " + data[:1000])
        if len(lines) == 20:
            break
    return lines


def airtable(api):
    owner = key(api.get("/v0/meta/whoami")["id"])
    path = f"/v0/{api.resource}/{api.table}"
    query = {"pageSize": 100, "filterByFormula": "IS_AFTER(CREATED_TIME(), DATEADD(NOW(), -7, 'days'))"}
    records, seen = [], set()
    while True:
        page = api.get(path, **query)
        records.extend(items(page["records"], 100))
        if "offset" not in page:
            break
        cursor = text(page["offset"])
        require(len(cursor) <= 1024 and cursor not in seen and len(seen) < 3)
        seen.add(cursor)
        query["offset"] = cursor
    rows = []
    for record in sorted(records, key=lambda r: (utc(r["createdTime"]), r["id"]), reverse=True)[:100]:
        identifier = key(record["id"], r"rec[A-Za-z0-9]{14}")
        lines = fields_for_record(record["fields"])
        if lines:
            rows.append(row("/".join((api.resource, api.table, identifier)), lines[0],
                            "\n".join(lines), utc(record["createdTime"])))
    return owner, rows


READERS = {"jira": jira, "confluence": confluence, "figma": figma, "airtable": airtable}


def export(job):
    output = Path(job["output"])
    require(output.is_absolute() and output.is_dir() and not output.is_symlink())
    api = API(job)
    owner, rows = READERS[api.slug](api)
    if not rows:
        return 0
    account = hashlib.sha256((api.slug + "/" + owner).encode()).hexdigest()
    for item in rows:
        item.update(source=api.slug, account=account)
        require(not any(secret in value for secret in api.secrets for value in item.values()))
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    return publish.publish(output / (api.slug + ".posfeed"), data)
