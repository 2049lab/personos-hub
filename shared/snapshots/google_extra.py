"""Read one Google service through gws with an explicit account. See google_extra.md."""
from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import google
import publish

SERVICES = ("googledrive", "googletasks", "googlecontacts")
MAX_PAGES = 25
FOLDER_MIME = "application/vnd.google-apps.folder"


def require(value):
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise google.ExportError("Missing Google record field.")
    return value.strip()


def address(value):
    if not isinstance(value, str) or not re.fullmatch(r"[^\s/@]+@[^\s/@]+", value):
        raise google.ExportError("Use the primary email of your Google account.")
    return value.casefold()


def primary(item, field, name):
    values = item.get(field, [])
    if not values:
        return ""
    selected = [v for v in values if v["metadata"].get("primary") is True]
    if len(selected) != 1:
        raise google.ExportError("Ambiguous primary contact field.")
    return require(selected[0][name])


def identity(slug):
    if slug == "googledrive":
        user = google.gws("drive about get", fields="user(emailAddress,permissionId)")["user"]
        return address(user["emailAddress"]), require(user["permissionId"])
    profile = google.gws("people people get", resourceName="people/me", personFields="emailAddresses",
                         sources=["READ_SOURCE_TYPE_PROFILE"],
                         fields="resourceName,emailAddresses(value,metadata(primary,verified))")
    email = primary(profile, "emailAddresses", "value")
    if not any(v["metadata"].get("primary") is True and v["metadata"].get("verified") is True
               for v in profile["emailAddresses"]):
        raise google.ExportError("Cannot verify the primary Google profile address.")
    return address(email), require(profile["resourceName"])


class Session:
    """A gws invocation is a new process. Check the live principal around each data request."""

    def __init__(self, slug, expected):
        expected = address(expected)
        self.slug = slug
        self.principal = identity(slug)
        if self.principal[0] != expected:
            raise google.ExportError("Google account mismatch. Check the active gws login.")
        self.account = google.digest(slug + "/" + self.principal[1])
        self.calls = 0
        self.start = time.monotonic()

    def pages(self, command, key, limit, **params):
        tokens = set()
        size_key = "maxResults" if command.startswith("tasks ") else "pageSize"
        params[size_key] = min(100, limit)
        seen = 0
        while True:
            self.calls += 1
            if self.calls > MAX_PAGES or time.monotonic() - self.start > 50:
                raise google.ExportError("Google request budget exceeded.")
            page = google.gws(command, **params)
            # This check is also the precondition for the next page.
            if identity(self.slug) != self.principal:
                raise google.ExportError("Google account changed during export.")
            if page.get("incompleteSearch"):
                raise google.ExportError("Incomplete Google results.")
            values = page.get(key, [])
            if not isinstance(values, list) or len(values) > params[size_key]:
                raise google.ExportError("Invalid Google result page.")
            if key not in page and page.get("totalItems") != 0 and not page.get("kind") and not page.get("nextPageToken"):
                raise google.ExportError("Unexpected empty Google response.")
            for item in values:
                yield item
                seen += 1
                if seen >= limit:
                    return
            if "nextPageToken" not in page:
                return
            token = require(page["nextPageToken"])
            if token in tokens:
                raise google.ExportError("Repeated Google page.")
            tokens.add(token)
            params["pageToken"] = token

    def row(self, key, title, updated, content):
        return dict(source=self.slug, account=self.account, id=google.digest(require(key)),
                    title=google.label(title, "(Untitled)"), text=require(content),
                    timestamp=google.timestamp(datetime.fromisoformat(require(updated))))


def drive(session, limit):
    files = session.pages("drive files list", "files", limit, spaces="drive", corpora="user",
                          q=f"trashed = false and mimeType != '{FOLDER_MIME}'", orderBy="modifiedTime desc",
                          fields="kind,incompleteSearch,nextPageToken,files(id,name,mimeType,modifiedTime,trashed)")
    for item in files:
        if item["trashed"] is not False or item["mimeType"] == FOLDER_MIME:
            continue
        link = "https://drive.google.com/open?id=" + quote(require(item["id"]), safe="")
        yield session.row(item["id"], item["name"], item["modifiedTime"], require(item["mimeType"]) + "\n" + link)


def tasks(session, limit):
    lists = session.pages("tasks tasklists list", "items", 20, fields="kind,nextPageToken,items(id,title)")
    count = 0
    for group in lists:
        key = require(group["id"])
        values = session.pages("tasks tasks list", "items", limit - count, tasklist=key,
                               showCompleted=False, showHidden=False, showDeleted=False, showAssigned=False,
                               fields="kind,nextPageToken,items(id,title,status,updated,due,notes,deleted,hidden)")
        for item in values:
            if item.get("deleted") or item.get("hidden") or item["status"] == "completed":
                continue
            if item["status"] != "needsAction":
                raise google.ExportError("Unknown Google task status.")
            content = [google.label(group["title"], "(Task list)")]
            if item.get("due"):
                content.append(datetime.fromisoformat(require(item["due"])).date().isoformat())
            if item.get("notes"):
                content.append(require(item["notes"]))
            yield session.row(key + "\n" + require(item["id"]), item["title"], item["updated"], "\n".join(content))
            count += 1
            if count >= limit:
                return


def contacts(session, limit):
    people = session.pages("people people connections list", "connections", limit,
                           resourceName="people/me", sources=["READ_SOURCE_TYPE_CONTACT"],
                           personFields="metadata,names,emailAddresses,phoneNumbers",
                           sortOrder="LAST_MODIFIED_DESCENDING",
                           fields="nextPageToken,totalItems,connections(metadata(deleted,sources(type,id,updateTime)),"
                                  "names(displayName,metadata(primary)),emailAddresses(value,metadata(primary)),"
                                  "phoneNumbers(value,metadata(primary)))")
    for person in people:
        if person["metadata"].get("deleted"):
            continue
        sources = person["metadata"]["sources"]
        if not sources or any(s["type"] != "CONTACT" for s in sources):
            raise google.ExportError("Unexpected address book source.")
        name = primary(person, "names", "displayName")
        email = primary(person, "emailAddresses", "value")
        phone = primary(person, "phoneNumbers", "value")
        if not (name or email or phone):
            continue
        key = "\n".join(sorted(require(s["id"]) for s in sources))
        updated = max(google.timestamp(datetime.fromisoformat(require(s["updateTime"]))) for s in sources)
        content = "\n".join(value for value in [email, phone] if value) or "Google Contacts"
        yield session.row(key, name or email or phone, updated, content)


def export(slug, folder, expectedEmail, limit=100):
    """Write one authorized snapshot. The caller grants exactly this service and email for this run."""
    if slug not in SERVICES or not 1 <= limit <= 2000:
        raise google.ExportError("Choose one supported service and a limit from 1 to 2000.")
    folder = Path(folder)
    collector = {"googledrive": drive, "googletasks": tasks, "googlecontacts": contacts}[slug]
    with google.lock(folder, f".{slug}.running"):
        session = Session(slug, expectedEmail)
        rows = list(collector(session, limit))
        if not rows:
            return 0
        payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
        return publish.publish(folder / (slug + ".posfeed"), payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("service", choices=SERVICES)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--account", required=True, help="Expected primary Google email")
    parser.add_argument("--limit", type=int, default=100)
    args = parser.parse_args()
    try:
        count = export(args.service, args.folder, args.account, args.limit)
    except (google.ExportError, publish.FeedError) as exc:
        sys.exit(str(exc))
    except (OSError, subprocess.SubprocessError):
        sys.exit("Check gws availability, active exports and folder permissions.")
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError):
        sys.exit("Invalid Google response. Existing snapshot preserved.")
    print(f"Published {count} records." if count else "No matching records. Existing snapshot kept.")


if __name__ == "__main__":
    main()
