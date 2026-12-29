"""Inspect ordinary Markdown notes inside a single explicitly selected Obsidian vault."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import heapq
import os
from pathlib import Path
import stat
import sys

DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
READ_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
MAX_ENTRIES = 100_000
MAX_NOTES = 100
MAX_NOTE_BYTES = 256 * 1024


@contextmanager
def opened(parent, component, flags=DIR_FLAGS):
    descriptor = os.open(component, flags, dir_fd=parent)
    try:
        yield descriptor
    finally:
        os.close(descriptor)


@contextmanager
def descend(start, parts):
    """Only open single components relative to a pinned, verified directory."""
    with opened(start, ".") as first:
        current = first
        try:
            for part in parts:
                child = os.open(part, DIR_FLAGS, dir_fd=current)
                if current != first:
                    os.close(current)
                current = child
            yield current
        finally:
            if current != first:
                os.close(current)


def unavailable(info):
    # macOS file providers may otherwise download content on open.
    return getattr(info, "st_flags", 0) & (getattr(stat, "UF_HIDDEN", 0x8000) | 0x40000000)


def identity(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def recent_notes(root):
    device = os.fstat(root).st_dev
    remaining = MAX_ENTRIES

    def walk(parent, path):
        nonlocal remaining
        with os.scandir(parent) as items:
            for entry in items:
                remaining -= 1
                if remaining < 0:
                    raise ValueError()
                if entry.name.startswith(".") or entry.name in ("node_modules", "__pycache__"):
                    continue
                info = entry.stat(follow_symlinks=False)
                if info.st_dev != device or unavailable(info):
                    continue
                parts = path + (entry.name,)
                if stat.S_ISDIR(info.st_mode) and len(parts) <= 32:
                    with opened(parent, entry.name) as folder:
                        if identity(os.fstat(folder)) != identity(info):
                            raise ValueError()
                        yield from walk(folder, parts)
                elif (stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                      and entry.name.lower().endswith(".md") and 0 < info.st_size <= MAX_NOTE_BYTES):
                    yield info.st_mtime_ns, parts, identity(info)

    return heapq.nlargest(MAX_NOTES, walk(root, ()))


def read_note(root, parts, expected):
    with descend(root, parts[:-1]) as parent, opened(parent, parts[-1], READ_FLAGS) as fd:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or unavailable(info)
                or identity(info) != expected):
            raise ValueError()
        with os.fdopen(fd, "rb", closefd=False) as stream:
            data = stream.read(MAX_NOTE_BYTES + 1)
        if len(data) != info.st_size or identity(os.fstat(fd)) != expected:
            raise ValueError()
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return ""


def read_vault(location):
    vault = Path(location)
    if not vault.is_absolute() or vault.anchor != "/" or len(vault.parts) < 2 or ".." in vault.parts:
        raise ValueError()
    # System aliases /var and /tmp on macOS are the only accepted substitutions.
    if sys.platform == "darwin" and vault.parts[1] in ("tmp", "var"):
        vault = Path("/private", *vault.parts[1:])
    rows = []
    with opened(None, "/") as base, descend(base, vault.parts[1:]) as root:
        info = os.fstat(root)
        with opened(root, ".obsidian"):
            pass  # Require the standard vault marker without reading its contents.
        for modified_ns, parts, expected in recent_notes(root):
            body = read_note(root, parts, expected)
            if not body.strip() or "\0" in body:
                continue
            relative = "/".join(parts)
            identifier = hashlib.sha256(relative.encode()).hexdigest()
            timestamp = datetime.fromtimestamp(modified_ns // 10**9, timezone.utc).isoformat()
            rows.append((identifier, relative[:-3], body, timestamp))
    return f"{info.st_dev}/{info.st_ino}", rows
