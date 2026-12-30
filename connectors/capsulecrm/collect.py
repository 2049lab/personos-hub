"""Collect open tasks assigned to the token owner across all Capsule task pages."""
from __future__ import annotations

from contextlib import closing
from datetime import date, datetime, timezone
from hashlib import sha256
from http.client import HTTPSConnection
import json
import os
from pathlib import Path
import re
import sys
from time import monotonic
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish

HOST = "api.capsulecrm.com"
PAGE_SIZE = 100
NEXT = re.compile(r';\s*rel\s*=\s*(?:"next"|next)\s*(?:[,;]|$)', re.I)


def require(ok):
    if not ok:
        raise ValueError("Invalid Capsule grant or response.")


def identifier(value):
    require(type(value) in (int, str) and re.fullmatch(r"[1-9][0-9]{0,18}", str(value)))
    return str(value)


def get(token, path):
    headers = {"Authorization": "Bearer " + token, "Accept": "application/json", "User-Agent": "PersonOS-Hub"}
    with closing(HTTPSConnection(HOST, timeout=10)) as conn:
        conn.request("GET", path, headers=headers)
        with conn.getresponse() as response:
            require(response.status == 200)
            raw = response.read(publish.MAX_BYTES + 1)
            require(len(raw) <= publish.MAX_BYTES and not response.length)
            link = response.getheader("Link", "")
    data = json.loads(raw, object_pairs_hook=publish.unique_fields)
    require(isinstance(data, dict) and not data.get("error") and not data.get("errors"))
    return data, link


def tasks(token):
    deadline = monotonic() + 100
    page = 1
    seen = set()
    while True:
        require(monotonic() < deadline)
        params = urlencode(dict(status="open", page=page, perPage=PAGE_SIZE))
        response, link = get(token, "/api/v2/tasks?" + params)
        batch = response["tasks"]
        require(isinstance(batch, list) and len(batch) <= PAGE_SIZE and all(isinstance(t, dict) for t in batch))
        ids = tuple(sorted(identifier(task["id"]) for task in batch))
        require(ids not in seen)
        seen.add(ids)
        yield from batch
        # Link indicates continuation. Rebuild the page locally to keep the grant on the fixed endpoint.
        if not NEXT.search(link) and (link or len(batch) < PAGE_SIZE):
            break
        page += 1


def record(task, account):
    description = task["description"]
    require(isinstance(description, str) and description.strip())
    title = "".join(c for c in " ".join(description.split()) if c.isprintable())
    if len(title.encode()) > 512:
        title = title.encode()[:509].decode(errors="ignore") + "…"
    lines = [description.strip(), "OPEN"]
    if task.get("dueOn"):
        lines.append(date.fromisoformat(task["dueOn"]).isoformat())
    instant = datetime.fromisoformat(task["updatedAt"])
    require(instant.tzinfo is not None)
    stamp = instant.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    return dict(source="capsulecrm", account=account, id=identifier(task["id"]),
                title=title, text="\n".join(lines), timestamp=stamp)


def collect(job):
    folder = Path(job["output"])
    token = job["token"]
    require(job["id"] == "capsulecrm" and folder.is_absolute() and folder.is_dir() and not folder.is_symlink())
    require(isinstance(token, str) and re.fullmatch(r"[A-Za-z0-9._~+/=-]{1,4096}", token))
    profile, _ = get(token, "/api/v2/users/current")
    owner = identifier(profile["user"]["id"])
    account = sha256(("capsulecrm/" + owner).encode()).hexdigest()
    selected = {}
    for task in tasks(token):
        if task.get("owner") is None or identifier(task["owner"]["id"]) != owner or task["status"] != "OPEN":
            continue
        row = record(task, account)
        require(all(token not in value for value in row.values()))
        previous = selected.get(row["id"])
        if previous is None or row["timestamp"] >= previous["timestamp"]:
            selected[row["id"]] = row
    rows = list(selected.values())
    for index in range(0, len(rows), 2000):
        name = "capsulecrm.posfeed" if not index else f"capsulecrm-{index // 2000 + 1}.posfeed"
        payload = json.dumps(rows[index:index + 2000], ensure_ascii=False, separators=(",", ":")).encode()
        publish.publish(folder / name, payload)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        data = sys.stdin.buffer.read(65537)
        require(len(data) <= 65536)
        collect(json.loads(data, object_pairs_hook=publish.unique_fields))
    except Exception:
        sys.exit("Capsule sync failed.")
