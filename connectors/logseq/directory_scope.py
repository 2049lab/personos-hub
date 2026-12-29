"""Read a bounded snapshot of a selected Logseq file graph, never its configuration."""
from __future__ import annotations

from collections import Counter
from contextlib import contextmanager, ExitStack
from datetime import date, datetime, time, timezone
from hashlib import sha256
import heapq
import json
import os
from pathlib import Path
import re
import stat
import sys
import unicodedata

from publish import MAX_BYTES


DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
READ = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
MAX_ENTRIES = 100_000
MAX_FILES = 100
MAX_FILE_BYTES = 256 * 1024
DAY = re.compile(r"([0-9]{4})([_-]?)([0-9]{2})\2([0-9]{2})")
PRIVATE_NAME = re.compile(r"^(?:private|secret|noexport|confidential|私密|隐私)(?:[. _-]|$)", re.I)
PRIVATE_CONTENT = re.compile(
    r"(?im)^[ \t]*(?:[-*+][ \t]+)?(?:#\+|:)?(?:"
    r"(?:private|confidential|noexport)[ \t]*:{1,2}[ \t]*['\"]?(?:true|yes|1|t|on)\b|"
    r"(?:public|publish)[ \t]*:{1,2}[ \t]*['\"]?(?:false|no|0|nil|off)\b|"
    r"(?:filetags|tags|visibility)[ \t]*:{1,2}[^\n]*\b(?:private|noexport|confidential|私密|隐私)\b)"
    r"|(?:#(?:\[\[)?|:)(?:private|noexport|confidential|crypt|私密|隐私)\b"
    r"|-----BEGIN (?:PGP MESSAGE|AGE ENCRYPTED FILE|[A-Z0-9 ]*PRIVATE KEY)-----"
)
TASK = re.compile(
    r"^(?:[-+]|\*+|#+)\s+(?:#+\s+)?"
    r"(TODO|DOING|NOW|LATER|DONE|WAITING|WAIT|IN-PROGRESS|CANCELLED|CANCELED|\[[ xX]\])(?:\s|$)"
)


def require(condition):
    if not condition:
        raise ValueError("Invalid graph or modified source.")


def unavailable(info):
    # UF_HIDDEN and SF_DATALESS on macOS. Opening a cloud placeholder can trigger a download.
    return getattr(info, "st_flags", 0) & (getattr(stat, "UF_HIDDEN", 0x8000) | 0x40000000)


def identity(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


@contextmanager
def graph_root(location):
    path = Path(location)
    require(path.anchor == "/" and len(path.parts) >= 3 and ".." not in path.parts)
    if sys.platform == "darwin" and path.parts[1] in ("var", "tmp"):
        path = Path("/private", *path.parts[1:])
    current = os.open("/", DIRECTORY)
    try:
        for component in path.parts[1:]:
            child = os.open(component, DIRECTORY, dir_fd=current)
            os.close(current)
            current = child
        yield current
    finally:
        os.close(current)


def open_sections(root, stack):
    """Pin real graph directories. A missing optional section is fine, a link is not."""
    sections = {}
    for name in ("logseq", "journals", "pages"):
        try:
            info = os.stat(name, dir_fd=root, follow_symlinks=False)
        except FileNotFoundError:
            if name == "logseq":
                raise
            continue
        require(stat.S_ISDIR(info.st_mode) and info.st_dev == os.fstat(root).st_dev and not unavailable(info))
        fd = os.open(name, DIRECTORY, dir_fd=root)
        stack.callback(os.close, fd)
        require(identity(os.fstat(fd)) == identity(info))
        if name != "logseq":
            sections[name] = fd
    require(sections)
    return sections


def candidates(sections):
    remaining = MAX_ENTRIES
    for section, parent in sections.items():
        device = os.fstat(parent).st_dev
        with os.scandir(parent) as entries:
            for entry in entries:
                remaining -= 1
                require(remaining >= 0)
                name = entry.name
                if (name.startswith((".", "~")) or not name.isprintable() or PRIVATE_NAME.match(name)
                        or not name.lower().endswith((".md", ".org"))):
                    continue
                info = entry.stat(follow_symlinks=False)
                if (stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_dev == device
                        and 0 < info.st_size <= MAX_FILE_BYTES and not unavailable(info)):
                    yield info.st_mtime_ns, section, name, identity(info)


def read_page(parent, name, expected):
    fd = os.open(name, READ, dir_fd=parent)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and not unavailable(info)
                and identity(info) == expected)
        raw = stream.read(MAX_FILE_BYTES + 1)
        require(len(raw) == info.st_size and identity(os.fstat(fd)) == expected)
        require(identity(os.stat(name, dir_fd=parent, follow_symlinks=False)) == expected)
    try:
        body = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return ""
    if not body.strip() or body.lstrip().startswith(("%PDF-", "GIF87a", "GIF89a")):
        return ""
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]", body) or PRIVATE_CONTENT.search(body):
        return ""
    return body


def tasks(body):
    counts = Counter()
    fence = None
    for line in body.splitlines():
        line = line.strip()
        if fence:
            if line.lower().startswith(fence):
                fence = None
        elif line.startswith(("```", "~~~")):
            fence = line[:3]
        elif line.lower().startswith("#+begin_src"):
            fence = "#+end_src"
        elif match := TASK.match(line):
            marker = match[1]
            if marker.startswith("["):
                marker = "TODO" if marker == "[ ]" else "DONE"
            counts[marker] += 1
    return " · ".join(f"{key} {count}" for key, count in counts.items())


def journal_day(stem):
    if match := DAY.fullmatch(stem):
        try:
            return date(int(match[1]), int(match[3]), int(match[4]))
        except ValueError:
            pass
    return None


def entry(account, section, name, modified, body):
    stem = Path(name).stem
    day = journal_day(stem) if section == "journals" else None
    if day:
        title = "Journal · " + day.isoformat()
        when = datetime.combine(day, time.min).astimezone()
    else:
        title = ("Journal · " if section == "journals" else "Page · ") + stem.replace("___", "/")
        when = datetime.fromtimestamp(modified // 10**9, timezone.utc)
    summary = tasks(body)
    content = f"Tasks · {summary}\n\n{body}" if summary else body
    key = sha256(unicodedata.normalize("NFC", f"{section}/{name}").encode()).hexdigest()
    return dict(source="logseq", account=account, id=key, title=title.encode()[:512].decode(errors="ignore"),
                text=content, timestamp=when.isoformat(timespec="seconds"))


def snapshot(location):
    rows = []
    size = 2
    with graph_root(location) as root, ExitStack() as stack:
        graph = identity(os.fstat(root))[:2]
        account = sha256(f"logseq/{graph[0]}/{graph[1]}".encode()).hexdigest()
        sections = open_sections(root, stack)
        for modified, section, name, expected in heapq.nlargest(MAX_FILES, candidates(sections)):
            body = read_page(sections[section], name, expected)
            if not body:
                continue
            record = entry(account, section, name, modified, body)
            data = json.dumps(record, separators=(",", ":"), ensure_ascii=False).encode()
            size += len(data) + 1
            if size > MAX_BYTES:
                break
            rows.append(data)
        with graph_root(location) as current:
            require(identity(os.fstat(current))[:2] == graph)
            for section, fd in sections.items():
                require(identity(os.stat(section, dir_fd=current, follow_symlinks=False)) == identity(os.fstat(fd)))
    return b"[" + b",".join(rows) + b"]" if rows else None
