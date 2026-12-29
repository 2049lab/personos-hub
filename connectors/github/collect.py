"""Collect the newest GitHub issues and PRs created by or assigned to this user."""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import sys

# The host verifies the manifest digests and stages these modules as siblings.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import apps
import publish

LIMIT = 100


def github_id(value):
    if type(value) is not int or value <= 0:
        raise apps.ExportError("Expected a numeric GitHub ID.")
    return value


def personal_issue(issue, owner, scope):
    author = issue.get("user")
    created = author is not None and github_id(author["id"]) == owner
    assigned = any(github_id(user["id"]) == owner for user in apps.items(issue["assignees"]))
    if (scope == "assigned" and not assigned) or (scope == "created" and not created):
        raise apps.ExportError("Unexpected GitHub author or assignee.")
    kind = "PR" if "pull_request" in issue else "Issue"
    status = [kind, apps.text(issue["state"])]
    if created:
        status.append("Created by me")
    if assigned:
        status.append("Assigned to me")
    return apps.record(github_id(issue["id"]), issue["title"], issue["updated_at"], " · ".join(status),
                       apps.permalink(issue["html_url"], "github.com"), issue.get("body"))


def snapshot(api):
    owner = github_id(api("/user")["id"])
    latest = {}
    # Each scope is sorted by update time. Its first 100 cover the combined top 100.
    for scope in ("assigned", "created"):
        page = apps.items(api("/issues", filter=scope, state="all", sort="updated", direction="desc",
                              per_page=LIMIT, page=1))
        if len(page) > LIMIT:
            raise apps.ExportError("Unexpected GitHub result count.")
        for issue in page:
            row = personal_issue(issue, owner, scope)
            # The Issues endpoint uses the same issue ID for a PR in both lists.
            previous = latest.get(row["id"])
            if previous is None or row["timestamp"] >= previous["timestamp"]:
                latest[row["id"]] = row
    ordered = sorted(latest.values(), key=lambda v: (v["timestamp"], int(v["id"])), reverse=True)
    return owner, ordered[:LIMIT]


def collect(grant):
    folder = Path(grant["output"])
    if grant["id"] != "github" or not folder.is_absolute() or folder.is_symlink() or not folder.is_dir():
        raise apps.ExportError("Invalid GitHub grant.")
    os.environ["PERSONOS_GITHUB_TOKEN"] = grant["token"]
    api = apps.Client("github")
    owner, rows = snapshot(api)
    if not rows:
        return
    account = sha256(f"github/{owner}".encode()).hexdigest()
    for row in rows:
        row.update(source="github", account=account)
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    if grant["token"].encode() in data:
        raise apps.ExportError("Credential in GitHub response.")
    publish.publish(folder / "github.posfeed", data)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        payload = sys.stdin.buffer.read(12289)
        if len(payload) > 12288:
            raise apps.ExportError("Oversized grant.")
        collect(json.loads(payload, object_pairs_hook=publish.unique_fields))
    except Exception:
        sys.exit("The GitHub collection did not complete.")
