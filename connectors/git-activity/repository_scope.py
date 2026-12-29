"""Turn selected working copies into a bounded set of local commit IDs, never Git options."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import stat
import sys

MAX_ROOTS = 12
MAX_HEADS = 1024
OID = re.compile(rb"[0-9a-f]{40}")


def regular(path: Path, size: int = 1024) -> bytes:
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("Unexpected ref type.")
        value = stream.read(size + 1)
        if len(value) > size:
            raise ValueError("Oversized ref.")
        return value.strip()


def branches(git: Path) -> list[str]:
    """Loose refs override their packed entries. Only literal SHAs reach git log."""
    head = regular(git / "HEAD")
    tips = {}
    if OID.fullmatch(head):
        tips[b"HEAD"] = head
    elif not re.fullmatch(rb"ref: refs/heads/[^\s]+", head):
        raise ValueError("Unsupported HEAD.")
    packed = git / "packed-refs"
    if os.path.lexists(packed):
        for line in regular(packed, 4 * 1024 * 1024).splitlines():
            if line.startswith((b"#", b"^")):
                continue
            oid, _, name = line.partition(b" ")
            if not OID.fullmatch(oid) or not name.startswith(b"refs/"):
                raise ValueError("Unsupported packed ref.")
            if name.startswith(b"refs/heads/"):
                tips[name] = oid
    roots = [git / "refs/heads"]
    visited = 0
    while roots:
        parent = roots.pop()
        if parent.is_symlink() or not parent.is_dir():
            raise ValueError("Expected a local branch directory.")
        with os.scandir(parent) as entries:
            for entry in entries:
                visited += 1
                if visited > MAX_HEADS * 2:
                    raise ValueError("Too many branch entries.")
                path = Path(entry.path)
                if entry.is_dir(follow_symlinks=False):
                    roots.append(path)
                    continue
                oid = regular(path)
                if not OID.fullmatch(oid):
                    raise ValueError("Unsupported branch.")
                tips[os.fsencode(path.relative_to(git))] = oid
    if len(tips) > MAX_HEADS:
        raise ValueError("Too many local branches.")
    return sorted({oid.decode("ascii") for oid in tips.values()})


def validate_objects(objects: Path) -> None:
    """Refuse linked packs or loose objects before Git can follow them."""
    pending = [objects]
    count = 0
    while pending:
        parent = pending.pop()
        with os.scandir(parent) as entries:
            for entry in entries:
                count += 1
                if count > 65536 or entry.is_symlink() or entry.name.endswith(".promisor"):
                    raise ValueError("Unrecognized object store.")
                if entry.is_dir(follow_symlinks=False):
                    path = Path(entry.path)
                    if (path not in (objects / "info/commit-graphs", objects / "pack/multi-pack-index.d")
                            and (parent != objects or not re.fullmatch(r"info|pack|[0-9a-f]{2}", entry.name))):
                        raise ValueError("Unsupported object directory.")
                    pending.append(path)
                elif not entry.is_file(follow_symlinks=False):
                    raise ValueError("Unsupported object type.")


def selection(encoded: str, output: Path) -> list[tuple[str, Path, list[str]]]:
    paths = json.loads(encoded)
    if not isinstance(paths, list) or not 1 <= len(paths) <= MAX_ROOTS:
        raise ValueError("Choose 1–12 repositories.")
    selected = []
    seen = set()
    for value in paths:
        root = Path(value)
        if not root.is_absolute() or ".." in root.parts:
            raise ValueError("Choose absolute repository roots.")
        if sys.platform == "darwin" and root.parts[1:2] in (("tmp",), ("var",)):
            root = Path("/private", *root.parts[1:])
        if root.resolve(strict=True) != root or root in seen or output.is_relative_to(root):
            raise ValueError("Choose unique, absolute, ordinary directories.")
        seen.add(root)
        git = root / ".git"
        objects = git / "objects"
        for directory in (git, git / "refs", objects, objects / "info", objects / "pack"):
            if directory.is_symlink() or not directory.is_dir():
                raise ValueError("Expected a full local Git working copy.")
        if any(os.path.lexists(git / name) for name in (
                "shallow", "commondir", "objects/info/alternates", "objects/info/http-alternates")):
            raise ValueError("Shared or shallow object store.")
        validate_objects(objects)
        selected.append((root.name, objects, branches(git)))
    return selected
