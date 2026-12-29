"""Publish one bounded GitLab snapshot from three personal scopes."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import sys

# The host stages the reviewed modules together and runs Python with -IB.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import apps
import publish
from gitlab_instance import GitLabClient

LIMIT = 100
MAX_JOB = 12288
LINK = re.compile(r"(?:[a-z][a-z0-9+.-]*://|www\.|gitlab\.com/|mailto:|//)\S+", re.I)


def numeric_id(item):
    value = item.get("id") if isinstance(item, dict) else None
    if type(value) is not int or value < 1:
        raise apps.ExportError("Invalid GitLab ID.")
    return value


def page(api, resource, scope, owner):
    # Earlier self-managed releases support reviewer_id but lack reviews_for_me.
    filters = {"scope": scope}
    if scope == "reviews_for_me" and not api.public:
        filters = {"scope": "all", "reviewer_id": owner}
    data = apps.items(api(f"/api/v4/{resource}", **filters, state="all",
                          order_by="updated_at", sort="desc", page=1, per_page=LIMIT))
    if len(data) > LIMIT:
        raise apps.ExportError("Unexpected GitLab page size.")
    return data


def issue_status(item, owner):
    if owner not in {numeric_id(user) for user in apps.items(item["assignees"])}:
        raise apps.ExportError("Unexpected issue assignee.")
    if item["state"] not in {"opened", "closed"}:
        raise apps.ExportError("Unexpected issue state.")
    return f"Issue · assigned · {item['state']}"


def merge_status(item, owner, scope):
    author = owner == numeric_id(item["author"])
    reviewer = owner in {numeric_id(user) for user in apps.items(item["reviewers"])}
    if not (author if scope == "created_by_me" else reviewer):
        raise apps.ExportError("Unexpected merge request role.")
    role = "author and reviewer" if author and reviewer else "author" if author else "reviewer"
    state = item["state"]
    if state not in {"opened", "closed", "locked", "merged"}:
        raise apps.ExportError("Unexpected merge request state.")
    status = f"Merge request · {role} · {state}"
    if state == "merged":
        status += "\nMerged at " + apps.stamp(item["merged_at"])
    elif item.get("merged_at") is not None:
        raise apps.ExportError("Unexpected merge time.")
    return status


def snapshot(api):
    owner = numeric_id(api("/api/v4/user"))
    account = api.account(owner)
    rows = {}
    for resource, scope in (("issues", "assigned_to_me"), ("merge_requests", "created_by_me"),
                            ("merge_requests", "reviews_for_me")):
        for item in page(api, resource, scope, owner):
            key = str(numeric_id(item))
            if resource == "issues":
                status = issue_status(item, owner)
            else:
                key = "mr:" + key
                status = merge_status(item, owner, scope)
            # Descriptions, web URLs, branch names, diffs and user profiles stay out of the feed.
            title = apps.text(item["title"])
            if any(secret in title for secret in api.secrets):
                raise apps.ExportError("Credential in title.")
            row = apps.record(key, LINK.sub("[link]", title), item["updated_at"], status)
            row.update(source="gitlab", account=account)
            # The same MR may occur in both scopes. A mid-run change needs a clean retry.
            if rows.setdefault(key, row) != row:
                raise apps.ExportError("Inconsistent GitLab snapshot.")
    return list(rows.values())


def collect(job):
    if job["id"] != "gitlab" or not all(isinstance(v, str) for v in job.values()):
        raise ValueError("Invalid GitLab job.")
    folder = Path(job["output"])
    if not folder.is_absolute() or folder.is_symlink() or not folder.is_dir():
        raise ValueError("Invalid destination.")
    os.environ["PERSONOS_GITLAB_TOKEN"] = job["token"]
    try:
        api = GitLabClient(job.get("instance", ""))
    finally:
        del os.environ["PERSONOS_GITLAB_TOKEN"]
    rows = snapshot(api)
    if rows:
        payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
        if any(secret.encode() in payload for secret in api.secrets):
            raise apps.ExportError("Credential in snapshot.")
        publish.publish(folder / "gitlab.posfeed", payload)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        raw = sys.stdin.buffer.read(MAX_JOB + 1)
        if len(raw) > MAX_JOB:
            raise ValueError("Job exceeds limit.")
        collect(json.loads(raw, object_pairs_hook=publish.unique_fields))
    except Exception:
        sys.exit("GitLab collection failed. Check the instance URL, token and read access.")
