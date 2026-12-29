"""Export one authorized account's work to a local PersonOS snapshot. See apps.md."""
from __future__ import annotations

import argparse
from contextlib import closing
from datetime import datetime, timezone
import fcntl
import hashlib
from http.client import HTTPException, HTTPSConnection
import json
import os
from pathlib import Path
import re
import stat
import sys
import time
from urllib.parse import urlencode, urlsplit

# Python -I excludes even the script directory. Trust only the reviewed sibling publisher.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish

HOSTS = {
    "github": "api.github.com", "gitlab": "gitlab.com", "linear": "api.linear.app",
    "todoist": "api.todoist.com", "notion": "api.notion.com", "trello": "api.trello.com",
    "asana": "app.asana.com", "clickup": "api.clickup.com",
}
MAX_CALLS = 48
MAX_PAGE = 100
MAX_NOTION_PAGES = 10


class ExportError(Exception):
    """Safe to display without logging request URLs, credentials or server responses."""


def credential(name):
    value = os.environ.get(name, "")
    if not re.fullmatch(r'[A-Za-z0-9._~:/+=-]{1,4096}', value):
        raise ExportError(f"Set a valid {name} for this service.")
    return value


class Client:
    """A single credential and fixed origin for this run. No redirects or ambient logins."""

    def __init__(self, service):
        self.host = HOSTS[service]
        token = credential(f"PERSONOS_{service.upper()}_TOKEN")
        self.secrets = [token]
        self.headers = {"Accept": "application/json", "User-Agent": "PersonOS-Task-Feed"}
        if service == "trello":
            key = credential("PERSONOS_TRELLO_KEY")
            self.secrets.append(key)
            self.headers["Authorization"] = f'OAuth oauth_consumer_key="{key}", oauth_token="{token}"'
        elif service == "gitlab":
            self.headers["PRIVATE-TOKEN"] = token
        elif service in {"linear", "clickup"}:
            self.headers["Authorization"] = token
        else:
            self.headers["Authorization"] = "Bearer " + token
        if service == "github":
            self.headers.update({"X-GitHub-Api-Version": "2026-03-10", "Accept": "application/vnd.github+json"})
        if service == "notion":
            self.headers["Notion-Version"] = "2026-12-01"
        self.calls = 0
        self.started = time.monotonic()
        self.next_call = self.started

    def __call__(self, path, *, body=None, **params):
        self.calls += 1
        if self.calls > MAX_CALLS or time.monotonic() - self.started >= 50:
            raise ExportError("Request budget exceeded. Reduce the record limit.")
        if self.host == HOSTS["notion"]:
            time.sleep(max(0, self.next_call - time.monotonic()))
            self.next_call = time.monotonic() + 0.4
        headers = dict(self.headers)
        if body is not None:
            headers["Content-Type"] = "application/json"
        query = urlencode({k: v for k, v in params.items() if v is not None})
        target = path + ("?" + query if query else "")
        with closing(HTTPSConnection(self.host, timeout=10)) as conn:
            if body is None:
                conn.request("GET", target, headers=headers)
            else:
                conn.request("POST", target, json.dumps(body).encode(), headers)
            with conn.getresponse() as response:
                if response.status in (401, 403):
                    raise ExportError("Access denied. Check account, token and read permissions.")
                if response.status == 429:
                    raise ExportError("Rate limited. Retry at a later interval.")
                if response.status != 200:
                    raise ExportError("Service request failed. Check access and try later.")
                raw = response.read(publish.MAX_BYTES + 1)
                if len(raw) > publish.MAX_BYTES or response.length:
                    raise ExportError("Response incomplete or too large.")
        data = json.loads(raw.decode(), object_pairs_hook=publish.unique_fields)
        if isinstance(data, dict) and ("error" in data or "errors" in data):
            raise ExportError("Service returned an error or a partial result.")
        return data


def text(value):
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise ExportError("Missing or invalid field.")
    return value.strip()


def identifier(value):
    return str(value) if type(value) is int and value > 0 else text(value)


def stamp(value):
    when = datetime.fromisoformat(text(value))
    if when.tzinfo is None:
        raise ExportError("Missing time zone.")
    return when.astimezone(timezone.utc).isoformat(timespec="seconds")


def title(value):
    value = " ".join(text(value).split())
    value = "".join(c for c in value if c.isprintable())
    if len(value.encode()) > 512:
        value = value.encode()[:509].decode(errors="ignore") + "…"
    return text(value)


def permalink(value, host):
    url = urlsplit(text(value))
    if url.scheme != "https" or url.netloc != host or not url.path.startswith("/"):
        raise ExportError("Unexpected source link.")
    return f"https://{host}{url.path}"


def record(key, name, updated, status, link=None, description=None):
    parts = [text(status)]
    if link:
        parts.append(link)
    if description is not None and not isinstance(description, str):
        raise ExportError("Invalid text response.")
    if description and description.strip():
        content = text(description)
        parts.append(content[:4096] + ("…" if len(content) > 4096 else ""))
    return dict(id=identifier(key), title=title(name), timestamp=stamp(updated), text="\n".join(parts))


def items(page):
    if not isinstance(page, list) or not all(isinstance(item, dict) for item in page):
        raise ExportError("Invalid list response.")
    return page


def check_owner(people, owner):
    if not any(identifier(user["id"]) == owner for user in items(people)):
        raise ExportError("Unexpected assignee.")


def pages(fetch, limit):
    """Cursor endpoints can return short or empty intermediate pages."""
    cursor, seen, count = None, set(), 0
    for _ in range(MAX_CALLS):
        size = min(MAX_PAGE, limit - count)
        values, cursor = fetch(size, cursor)
        if len(items(values)) > size:
            raise ExportError("Unexpected page size.")
        yield from values
        count += len(values)
        if cursor is None:
            return
        if text(cursor) in seen:
            raise ExportError("Repeated page cursor.")
        seen.add(cursor)
        if count == limit:
            return
    raise ExportError("Too many pages.")


def next_cursor(more, token):
    if type(more) is not bool:
        raise ExportError("Invalid pagination status.")
    return text(token) if more else None


def issues(api, limit, github):
    base = "" if github else "/api/v4"
    owner = identifier(api(base + "/user")["id"])
    params = (dict(filter="assigned", sort="updated", direction="desc") if github
              else dict(scope="assigned_to_me", order_by="updated_at", sort="desc"))
    rows = []
    size = min(MAX_PAGE, limit)
    for page in range(1, (limit + size - 1) // size + 1):
        batch = items(api(base + "/issues", state="all", per_page=size, page=page, **params))
        if len(batch) > size:
            raise ExportError("Unexpected issue count.")
        for issue in batch[:limit - len(rows)]:
            check_owner(issue["assignees"], owner)
            link = permalink(issue["html_url"], "github.com") if github else permalink(issue["web_url"], "gitlab.com")
            kind = "PR" if github and "pull_request" in issue else "Issue"
            rows.append(record(issue["id"], issue["title"], issue["updated_at"],
                               kind + " · " + text(issue["state"]), link,
                               issue.get("body" if github else "description")))
        if len(batch) < size:
            break
    return owner, rows


LINEAR = """
query MyIssues($first: Int!, $after: String) {
  viewer {
    id
    assignedIssues(first: $first, after: $after, orderBy: updatedAt) {
      nodes { id identifier title updatedAt state { name } description url }
      pageInfo { hasNextPage endCursor }
    }
  }
}
"""


def linear(api, limit):
    owner = None

    def fetch(size, cursor):
        nonlocal owner
        data = api("/graphql", body=dict(query=LINEAR, variables=dict(first=size, after=cursor)))
        viewer = data["data"]["viewer"]
        current = identifier(viewer["id"])
        if owner is not None and current != owner:
            raise ExportError("Account changed during export.")
        owner = current
        group = viewer["assignedIssues"]
        info = group["pageInfo"]
        return group["nodes"], next_cursor(info["hasNextPage"], info["endCursor"])

    rows = [record(v["id"], v["title"], v["updatedAt"], text(v["identifier"]) + " · " + text(v["state"]["name"]),
                   permalink(v["url"], "linear.app"), v.get("description")) for v in pages(fetch, limit)]
    return owner, rows


def todoist(api, limit):
    owner = identifier(api("/api/v1/user")["id"])

    def fetch(size, cursor):
        group = api("/api/v1/tasks", cursor=cursor, limit=size)
        return group["results"], group["next_cursor"]

    rows = []
    for v in pages(fetch, limit):
        # Shared projects may include other members' tasks.
        if v["checked"] or v["is_deleted"]:
            continue
        assigned = v.get("responsible_uid")
        creator = v.get("added_by_uid")
        if not ((assigned is not None and identifier(assigned) == owner) or
                (assigned is None and creator is not None and identifier(creator) == owner)):
            continue
        status = "Todoist · " + ("Due " + text(v["due"]["date"]) if v.get("due") else "Open")
        rows.append(record(v["id"], v["content"], v.get("updated_at") or v["added_at"],
                           status, description=v.get("description")))
    return owner, rows


def trello(api, limit):
    owner = identifier(api("/1/members/me", fields="username")["id"])
    fields = "name,desc,idMembers,closed,dateLastActivity,shortUrl,due,dueComplete"
    cards = items(api("/1/members/me/cards", filter="open", fields=fields))
    rows = []
    for v in sorted(cards, key=lambda card: stamp(card["dateLastActivity"]), reverse=True)[:limit]:
        if v["closed"] or not isinstance(v["idMembers"], list) or owner not in v["idMembers"]:
            raise ExportError("Unexpected Trello membership or card.")
        status = "Trello · " + ("Complete" if v.get("dueComplete") else "Open")
        if v.get("due"):
            status += " · Due " + stamp(v["due"])
        rows.append(record(v["id"], v["name"], v["dateLastActivity"], status,
                           permalink(v["shortUrl"], "trello.com"), v.get("desc")))
    return owner, rows


def rich_text(runs):
    return "".join(v["plain_text"] for v in items(runs)).strip()


def notion(api, limit):
    # Only page content explicitly shared with the integration is visible.
    owner = identifier(api("/v1/users/me")["id"])

    def fetch(size, cursor):
        body = dict(page_size=size, filter=dict(property="object", value="page"),
                    sort=dict(direction="descending", timestamp="last_edited_time"))
        if cursor is not None:
            body["start_cursor"] = cursor
        data = api("/v1/search", body=body)
        return data["results"], next_cursor(data["has_more"], data["next_cursor"])

    rows = []
    for v in pages(fetch, min(limit, MAX_NOTION_PAGES)):
        key = text(v["id"])
        if v["object"] != "page" or not re.fullmatch("[0-9a-fA-F-]{32,36}", key):
            raise ExportError("Unexpected Notion page.")
        if v.get("in_trash") or v.get("is_archived") or v.get("archived"):
            continue
        names = [rich_text(p["title"]) for p in v["properties"].values() if p["type"] == "title"]
        blocks = api(f"/v1/blocks/{key}/children", page_size=24)
        lines = []
        for block in items(blocks["results"]):
            kind = block["type"]
            if kind in {"heading_1", "heading_2", "heading_3", "paragraph", "to_do",
                        "bulleted_list_item", "numbered_list_item", "quote", "callout"}:
                lines.append(rich_text(block[kind]["rich_text"]))
        name = next((name for name in names if name), "Untitled page")
        rows.append(record(key, name, v["last_edited_time"], "Notion · Page excerpt",
                           "https://www.notion.so/" + key.replace("-", ""), "\n".join(lines)))
    return owner, rows


def asana(api, limit, workspace):
    owner = identifier(api("/api/1.0/users/me", opt_fields="gid")["data"]["gid"])

    def workspaces(size, cursor):
        data = api("/api/1.0/workspaces", opt_fields="gid", limit=size, offset=cursor)
        return asana_page(data)

    def tasks(size, cursor):
        fields = "gid,name,notes,modified_at,completed,assignee.gid,due_on,permalink_url"
        data = api("/api/1.0/tasks", workspace=team, assignee=owner, completed_since="now",
                   opt_fields=fields, limit=size, offset=cursor)
        return asana_page(data)

    rows = []
    teams = [workspace] if workspace else (identifier(v["gid"]) for v in pages(workspaces, 100))
    for team in teams:
        for v in pages(tasks, limit - len(rows)):
            if v["completed"] or identifier(v["assignee"]["gid"]) != owner:
                raise ExportError("Unexpected Asana task.")
            status = "Asana · " + ("Due " + text(v["due_on"]) if v.get("due_on") else "Open")
            rows.append(record(v["gid"], v["name"], v["modified_at"], status,
                               permalink(v["permalink_url"], "app.asana.com"), v.get("notes")))
        if len(rows) >= limit:
            break
    return owner, rows


def asana_page(data):
    page = data["next_page"]
    return data["data"], None if page is None else page["offset"]


def clickup(api, limit, workspace):
    owner = identifier(api("/api/v2/user")["user"]["id"])
    teams = [workspace] if workspace else [identifier(t["id"]) for t in items(api("/api/v2/team")["teams"])]
    rows = []
    for team in teams:
        if not re.fullmatch(r"[0-9]+", team):
            raise ExportError("Invalid ClickUp workspace.")
        for page in range(MAX_CALLS):
            data = api(f"/api/v2/team/{team}/task", page=page, order_by="updated", include_closed="false",
                       **{"assignees[]": owner})
            tasks = items(data["tasks"])
            for v in tasks[:limit - len(rows)]:
                check_owner(v["assignees"], owner)
                when = datetime.fromtimestamp(int(v["date_updated"]) // 1000, timezone.utc)
                rows.append(record(v["id"], v["name"], when.isoformat(), v["status"]["status"],
                                   permalink(v["url"], "app.clickup.com"), v.get("description")))
            if len(rows) == limit:
                return owner, rows
            if data.get("last_page", len(tasks) < MAX_PAGE):
                break
        else:
            raise ExportError("Too many ClickUp pages.")
    return owner, rows


def snapshot(service, api, limit, workspace):
    if service in {"github", "gitlab"}:
        return issues(api, limit, service == "github")
    if service in {"asana", "clickup"}:
        return (asana if service == "asana" else clickup)(api, limit, workspace)
    return {"linear": linear, "todoist": todoist, "trello": trello, "notion": notion}[service](api, limit)


def export(service, folder, limit=100, workspace=None):
    if service not in HOSTS or not 1 <= limit <= 2000:
        raise ExportError("Choose one service and a limit from 1 to 2000.")
    if workspace is not None and (service not in {"asana", "clickup"} or not re.fullmatch(r"[0-9]+", workspace)):
        raise ExportError("Specify a numeric Asana or ClickUp workspace ID.")
    api = Client(service)
    # Lock per service before requesting data so an older run cannot win a late rename.
    directory = publish.open_folder(folder)
    try:
        flags = os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK
        lock = os.open(f".{service}.running", flags, 0o600, dir_fd=directory)
    finally:
        os.close(directory)
    try:
        info = os.fstat(lock)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ExportError("Unexpected lock file.")
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        identity, rows = snapshot(service, api, limit, workspace)
        if not rows:
            return 0
        account = hashlib.sha256(f"{service}/{identity}".encode()).hexdigest()
        for row in rows:
            row.update(source=service, account=account)
        payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
        if any(value.encode() in payload for value in api.secrets):
            raise ExportError("An output field contains a configured credential.")
        return publish.publish(folder / f"{service}.posfeed", payload)
    finally:
        os.close(lock)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("service", choices=sorted(HOSTS))
    parser.add_argument("folder", type=Path, help="Dedicated existing PersonOS feed folder")
    parser.add_argument("--limit", type=int, default=100, help="1–2000 records, up to 10 Notion excerpts")
    parser.add_argument("--workspace", help="Restrict Asana or ClickUp to a numeric workspace ID")
    args = parser.parse_args()
    try:
        count = export(args.service, args.folder, args.limit, args.workspace)
    except (ExportError, publish.FeedError) as exc:
        sys.exit(str(exc))
    except BlockingIOError:
        sys.exit("Another export is in progress.")
    except (OSError, HTTPException):
        sys.exit("Check network access, file links and output folder permissions.")
    except (TypeError, ValueError, KeyError, AttributeError, OverflowError, RecursionError):
        sys.exit("Unexpected service response. Existing snapshot preserved.")
    print(f"Published {count} records." if count else "No matching records. Existing snapshot kept.")


if __name__ == "__main__":
    main()
