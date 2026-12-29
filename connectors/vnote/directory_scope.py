"""Read saved VNote v1 planner items from a single directory without following links."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import html
import json
import os
from pathlib import Path
import re
import stat
import sys
import unicodedata

from publish import unique_fields

DIRECTORY = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
READ = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
MAX_FILE = 2 * 1024 * 1024
MAX_TOTAL = 16 * 1024 * 1024
MAX_FILES = 64
MAX_ENTRIES = 10000
MAX_TASKS = 2000
CHECKBOX = re.compile(r"[-+*] \[([ xX])\][ \t]+(.+)")
INSTANT = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
                     r"(?:\.[0-9]{1,3})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])")
DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def require(ok):
    if not ok:
        raise ValueError("Invalid, unsupported or changed TODO input.")


def digest(key):
    return sha256(("vnote/" + key).encode()).hexdigest()


def identity(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


@contextmanager
def selected(path):
    path = Path(path)
    require(path.anchor == "/" and len(path.parts) >= 3 and ".." not in path.parts)
    if sys.platform == "darwin" and path.parts[1] in ("tmp", "var"):
        path = Path("/private", *path.parts[1:])
    fd = os.open("/", DIRECTORY)
    try:
        for piece in path.parts[1:]:
            child = os.open(piece, DIRECTORY, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


def planners(folder):
    files = {}
    total = 0
    device = os.fstat(folder).st_dev
    with os.scandir(folder) as entries:
        for count, entry in enumerate(entries, 1):
            require(count <= MAX_ENTRIES)
            name = entry.name
            if name.startswith((".", "~")) or not name.lower().endswith(".todo"):
                continue
            info = entry.stat(follow_symlinks=False)
            flags = getattr(info, "st_flags", 0)
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_dev != device
                    or flags & (getattr(stat, "UF_HIDDEN", 0x8000) | 0x40000000)):
                continue
            total += info.st_size
            require(info.st_size <= MAX_FILE and total <= MAX_TOTAL and len(files) < MAX_FILES)
            files[name] = identity(info)
    return files


def document(folder, name, expected):
    fd = os.open(name, READ, dir_fd=folder)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        require(identity(info) == expected and stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
        data = stream.read(MAX_FILE + 1)
        require(len(data) == info.st_size and identity(os.fstat(fd)) == expected)
    if not data.removeprefix(b"\xef\xbb\xbf").lstrip().startswith(b"<!-- todo:"):
        return None
    source = data.decode("utf-8-sig").replace("\r\n", "\n").lstrip("\n")
    require("\0" not in source)
    return source.split("\n")


def metadata(line, prefix):
    require(line.startswith(prefix) and line.rstrip().endswith("-->"))
    fields = json.loads(line.rstrip()[len(prefix):-3], object_pairs_hook=unique_fields)
    require(isinstance(fields, dict))
    return fields


def instant(fields, key):
    if key in fields:
        raw = fields[key]
        require(isinstance(raw, str) and INSTANT.fullmatch(raw))
        return datetime.fromisoformat(raw).astimezone(timezone.utc)
    return None


def task(checkbox, fields, account, cutoff):
    if "id" not in fields:
        return None
    key = fields["id"]
    require(isinstance(key, str) and 0 < len(key) <= 512 and key.strip() == key and key.isprintable())
    checked = checkbox[1] != " "
    created = instant(fields, "createdAt")
    completed = instant(fields, "completedAt")
    # An unchecked task can be reopened. Never infer a completion from the file time.
    when = completed if checked else created
    if when is None or (checked and when < cutoff):
        return None
    title = html.unescape(re.sub(r"\\([!-/:-@\[-\x60{-~])", r"\1", checkbox[2]))
    title = "".join(c if unicodedata.category(c) not in {"Cc", "Cf"} else " " for c in title)
    title = " ".join(title.split()).encode()[:512].decode(errors="ignore").strip()
    if not title:
        return None
    detail = ["已完成" if checked else "待办"]
    require(isinstance(fields.get("important", False), bool))
    if fields.get("important"):
        detail.append("重要")
    for field, label in (("due", "截止"), ("myDay", "我的一天")):
        if field in fields:
            value = fields[field]
            require(isinstance(value, str) and DAY.fullmatch(value))
            detail.append(f"{label} {date.fromisoformat(value).isoformat()}")
    if created:
        detail.append("创建 " + created.isoformat(timespec="seconds"))
    if checked:
        detail.append("完成 " + completed.isoformat(timespec="seconds"))
    return dict(source="vnote", account=account, id=digest("task/" + key), title=title,
                text=title + "\n" + " · ".join(detail), timestamp=when.isoformat(timespec="seconds"))


def tasks(lines, account, cutoff):
    # Match VNote's own writer: heading, list metadata, root checkbox and item metadata.
    version = metadata(lines[0], "<!-- todo:").get("version")
    require(type(version) is int and version == 1)
    active = False
    comment = False
    fence = None
    for n in range(1, len(lines) - 1):
        line = lines[n]
        if comment:
            comment = "-->" not in line
            continue
        if fence:
            if line.rstrip() == fence:
                fence = None
            continue
        if line.startswith("<!--"):
            comment = "-->" not in line
            continue
        if match := re.match(r"^(\x60{3,}|~{3,})", line):
            fence = match[1]
            continue
        following = lines[n + 1]
        if line.startswith("#"):
            active = False
            if line.startswith("## ") and following.startswith("<!-- todo-list:"):
                active = bool(metadata(following, "<!-- todo-list:").get("id"))
        elif active and following.startswith("  <!-- todo-item:"):
            checkbox = CHECKBOX.fullmatch(line)
            if checkbox:
                row = task(checkbox, metadata(following, "  <!-- todo-item:"), account, cutoff)
                if row:
                    yield row


def snapshot(location):
    records = {}
    cutoff = datetime.now(timezone.utc) - timedelta(days=30)
    with selected(location) as folder:
        device, inode = identity(os.fstat(folder))[:2]
        account = digest(f"folder/{device}/{inode}")
        files = planners(folder)
        recognized = False
        for name, expected in files.items():
            lines = document(folder, name, expected)
            if lines is None:
                continue
            recognized = True
            for row in tasks(lines, account, cutoff):
                require(records.setdefault(row["id"], row) == row and len(records) <= MAX_TASKS)
        require(recognized)
        with selected(location) as again:
            require(identity(os.fstat(again))[:2] == (device, inode) and planners(again) == files)
    rows = sorted(records.values(), key=lambda row: (row["timestamp"], row["id"]))
    return json.dumps(rows, ensure_ascii=False).encode() if rows else None
