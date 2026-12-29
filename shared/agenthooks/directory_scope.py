"""Read a bounded, replayable snapshot from one explicitly selected local directory."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

import publish

MAX_JOB = 12288
MAX_TURNS = 512
MAX_TEXT = 192 * 1024
MAX_BATCH = 7 * 1024 * 1024
PRIVATE = re.compile(r"<\s*/?\s*(?:think(?:ing)?|reasoning|tool_(?:call|result|use)|skill-context)\b", re.I)


def digest(*parts):
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()


def visible(value):
    if not isinstance(value, str) or not value.strip() or "\x00" in value or PRIVATE.search(value):
        return None
    if len(value.encode()) > MAX_TEXT:
        return None
    return value.strip()


def turn(identity, date, question, reply):
    prompt, answer = visible(question), visible(reply)
    if not prompt or not answer:
        return None
    if isinstance(date, str):
        date = datetime.fromisoformat(date.replace("Z", "+00:00"))
    if date.tzinfo is None:
        raise ValueError("Missing timezone")
    return dict(id=identity, timestamp=date.astimezone(timezone.utc).isoformat(timespec="seconds"),
                text=f"User\n{prompt}\n\nAssistant\n{answer}")


@contextmanager
def directory(path, parent=None):
    path = Path(path)
    if ".." in path.parts or (parent is None and not path.is_absolute()):
        raise ValueError("Invalid selection")
    if parent is not None and (path.is_absolute() or len(path.parts) != 1):
        raise ValueError("Expected a single directory name")
    if sys.platform == "darwin" and path.parts[1:2] in (("tmp",), ("var",)):
        path = Path("/private", *path.parts[1:])
    flags = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY
    folder = os.open("/", flags) if parent is None else os.dup(parent)
    try:
        for name in path.parts[1:] if parent is None else path.parts:
            child = os.open(name, flags, dir_fd=folder)
            os.close(folder)
            folder = child
        if os.fstat(folder).st_uid != os.getuid():
            raise ValueError("Not the owner's directory")
        yield folder
    finally:
        os.close(folder)


def read(folder, name, ceiling):
    if name in ("", ".", "..") or "/" in name:
        raise ValueError("Invalid entry")
    fd = os.open(name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=folder)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid()
                or info.st_size > ceiling):
            raise ValueError("Invalid local file")
        data = stream.read(ceiling + 1)
        current = os.fstat(fd)
        if len(data) != info.st_size or current.st_mtime_ns != info.st_mtime_ns:
            raise ValueError("Source changed during collection")
        return data


def collect(job, source, title, reader):
    if (set(job) != {"id", "account", "input", "output"} or not all(isinstance(v, str) for v in job.values())
            or job["id"] != source or job["account"] != "local"):
        raise ValueError("Invalid job")
    path, output = Path(job["input"]), Path(job["output"])
    if not output.is_absolute() or path == output or path in output.parents or output in path.parents:
        raise ValueError("Expected independent input and output directories")
    turns = {}
    with directory(path) as folder:
        for row in reader(folder, source):
            if row:
                row.update(source=source, title=title, account="local")
                turns[row["id"]] = row
    rows, size = [], 2
    for row in sorted(turns.values(), key=lambda r: (r["timestamp"], r["id"]), reverse=True):
        size += len(json.dumps(row, ensure_ascii=False).encode()) + 2
        if size > MAX_BATCH or len(rows) >= MAX_TURNS:
            break
        rows.append(row)
    if rows:
        publish.publish(output / f"{source}.posfeed", json.dumps(rows, ensure_ascii=False).encode())


def run(source, title, reader):
    os.umask(0o077)
    try:
        data = sys.stdin.buffer.read(MAX_JOB + 1)
        if len(data) > MAX_JOB:
            raise ValueError("Oversized job")
        collect(json.loads(data, object_pairs_hook=publish.unique_fields), source, title, reader)
    except Exception:
        sys.exit("Unable to read the selected conversation folder. Check the connection and try again.")
