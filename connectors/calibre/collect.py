"""Summarize a personal calibre library without inferring reading from additions."""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parent))
from directory_scope import library
from publish import publish, unique_fields


def clean(text, cap=512):
    plain = "".join(" " if unicodedata.category(c) in ("Cc", "Cf") else c for c in text)
    return " ".join(plain.split()).encode()[:cap].decode(errors="ignore").strip()


def utc(value):
    if isinstance(value, str):
        stamp = datetime.fromisoformat(value)
        if not stamp.tzinfo:
            stamp = stamp.replace(tzinfo=timezone.utc)
    else:
        stamp = datetime.fromtimestamp(value, timezone.utc)
    return stamp.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def records(location):
    account, books, authors, tags = library(location)
    for book in books:
        title, key = clean(book["title"]), book["id"]
        if not title or type(key) is not int or key <= 0:
            continue
        lines, events = [title], []
        for label, names in (("Authors", authors[key]), ("Tags", tags[key])):
            if names:
                lines.append(label + " · " + ", ".join(clean(name, 128) for name in names))
        if book["timestamp"]:
            added = utc(book["timestamp"])
            if added[:4] > "0101":  # calibre's undefined date uses year 101.
                events.append(added)
                lines.append("Added to library · " + added)
        if book["epoch"]:
            events.append(utc(book["epoch"]))
            fmt = book["format"] if re.fullmatch("[A-Za-z0-9]{1,12}", book["format"]) else ""
            lines.append(f"Desktop viewer position · {events[-1]} · {fmt} {book['pos_frac']:.1%}")
        if book["recent"]:
            events.append(utc(book["recent"]))
            lines.append(f"Local viewer · Highlights {book['highlights']} · Bookmarks {book['bookmarks']}")
            lines.append("Latest annotation update · " + events[-1])
        if events:
            identity = sha256(f"{account}/{key}/{book['uuid'] or ''}".encode()).hexdigest()
            yield dict(source="calibre", account=account, id=identity,
                       title=title, text="\n".join(lines), timestamp=max(events))


def main():
    os.umask(0o077)
    data = sys.stdin.buffer.read(12289)
    if len(data) > 12288:
        raise ValueError()
    job = json.loads(data, object_pairs_hook=unique_fields)
    if (job.keys() != {"id", "account", "input", "output"} or job["id"] != "calibre"
            or job["account"] != "local"):
        raise ValueError()
    output = Path(job["output"])
    if (not output.is_absolute() or output.is_symlink() or not output.is_dir()
            or any(output.iterdir()) or os.path.samefile(output, job["input"])):
        raise ValueError()
    rows = list(records(job["input"]))
    if rows:
        publish(output / "calibre.posfeed", json.dumps(rows, ensure_ascii=False).encode())


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit("Check the selected calibre library. If busy, close calibre and retry.")
