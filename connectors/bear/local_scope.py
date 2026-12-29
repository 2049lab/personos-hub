"""Match a single literal tag using the official Bear CLI's exact-tag search."""
from __future__ import annotations

import re
import unicodedata

SOURCE = "bear"
CLIENT = "/Applications/Bear.app/Contents/MacOS/bearcli"


def canonical(tag):
    return unicodedata.normalize("NFC", tag.strip().strip("#")).casefold()


def matches(tags, target):
    if isinstance(tags, str):
        tags = tags.split(",")
    if not isinstance(tags, list):
        raise ValueError("Cannot verify note tags.")
    return any(canonical(t["name"] if isinstance(t, dict) else t) == target for t in tags)


def read(scope, invoke):
    tag = scope.removeprefix("#")
    if (len(tag) > 128 or tag.isdecimal() or not re.fullmatch(r"\w[\w-]*(?:/\w[\w-]*)*", tag)):
        raise ValueError("Enter one Bear tag.")
    target = canonical(tag)
    data = invoke([CLIENT, "search", f"!#{tag} -@locked", "--format", "json", "--limit", "30",
                   "--fields", "all,content"])
    if isinstance(data, dict):
        if "error" in data:
            raise ValueError("Bear search failed.")
        data = data.get("notes", data.get("results"))
    if not isinstance(data, list) or len(data) > 30:
        raise ValueError("Invalid Bear search results.")
    items = []
    for entry in data:
        # Reject lock, trash, archive and sharing flags even if search returned a stale hit.
        if any(entry.get(key) not in (None, False, "false", "0") for key in (
                "encrypted", "locked", "isEncrypted", "isLocked", "is_encrypted", "is_locked",
                "shared", "isShared", "is_shared", "trashed", "isTrashed", "is_trashed",
                "archived", "isArchived", "is_archived")):
            continue
        if not matches(entry["tags"], target):
            continue
        modified = (entry.get("modified") or entry.get("modificationDate") or entry.get("modifiedAt")
                    or entry.get("modification_date") or entry.get("modified_at"))
        items.append(dict(id=entry.get("id") or entry["identifier"], modified=modified,
                          title=entry["title"], text=entry["content"]))
    return target, items
