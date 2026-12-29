"""Bounded daily reading summaries from KOReader's statistics.koplugin database."""
from __future__ import annotations

from contextlib import closing, contextmanager
from datetime import datetime, time, timedelta, timezone
from hashlib import sha256
import os
from pathlib import Path
import sqlite3
import stat
import sys
from time import monotonic
import unicodedata


DB = "statistics.sqlite3"
MAX_BYTES = 128 * 1024 * 1024
MAX_VISITS = 100_000
DAYS = 30
COLUMNS = {"book": {"id", "title", "pages"},
           "page_stat_data": {"id_book", "page", "start_time", "duration", "total_pages"}}


def require(condition):
    if not condition:
        raise ValueError("Invalid or unsettled reading statistics.")


def identity(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def ordinary(info):
    return stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and not (getattr(info, "st_flags", 0) & 0x40000000)


@contextmanager
def directory(location):
    path = Path(location)
    require(path.anchor == "/" and len(path.parts) >= 3 and ".." not in path.parts)
    if sys.platform == "darwin" and path.parts[1] in ("var", "tmp"):
        path = Path("/private", *path.parts[1:])
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    folder = os.open("/", flags)
    try:
        for component in path.parts[1:]:
            child = os.open(component, flags, dir_fd=folder)
            os.close(folder)
            folder = child
        yield folder
    finally:
        os.close(folder)


def stable_file(folder):
    # A nonempty journal or WAL calls for SQLite recovery or checkpointing by KOReader.
    for suffix in ("-wal", "-journal", "-shm"):
        try:
            info = os.stat(DB + suffix, dir_fd=folder, follow_symlinks=False)
        except FileNotFoundError:
            continue
        require(ordinary(info) and (suffix == "-shm" or info.st_size == 0))
    info = os.stat(DB, dir_fd=folder, follow_symlinks=False)
    require(ordinary(info) and 512 <= info.st_size <= MAX_BYTES and info.st_dev == os.fstat(folder).st_dev)
    return identity(info)


def image(folder, expected):
    fd = os.open(DB, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        require(ordinary(info) and identity(info) == expected)
        data = stream.read(info.st_size)
        require(len(data) == info.st_size and identity(os.fstat(fd)) == expected)
    require(stable_file(folder) == expected)
    require(data.startswith(b"SQLite format 3\0") and data[18:20] in (b"\1\1", b"\2\2"))
    # The in-memory SQLite deserializer expects rollback format even for a checkpointed WAL file.
    if data[18:20] == b"\2\2":
        data = data[:18] + b"\1\1" + data[20:]
    return data


def authorize(action, table, column, database, source):
    if action == sqlite3.SQLITE_SELECT:
        return sqlite3.SQLITE_OK
    if (action == sqlite3.SQLITE_READ and database == "main" and source is None
            and table in COLUMNS and column in COLUMNS[table]):
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def prepare(db):
    db.execute("PRAGMA trusted_schema=OFF")
    db.execute("PRAGMA temp_store=MEMORY")
    db.execute("PRAGMA query_only=ON")
    db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1024 * 1024)
    deadline = monotonic() + 8
    db.set_progress_handler(lambda: int(monotonic() >= deadline), 10000)
    tables = {name for name, in db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND sql LIKE 'CREATE TABLE %'")}
    require(COLUMNS.keys() <= tables)
    for table, required in COLUMNS.items():
        plain = {column[1] for column in db.execute(f"PRAGMA table_xinfo({table})") if column[6] == 0}
        require(required <= plain)
    db.set_authorizer(authorize)


def midnight(day):
    return int(datetime.combine(day, time.min).astimezone().timestamp())


def unique_length(intervals):
    """Union half-open intervals, counting overlaps only once."""
    total = end = 0
    for left, right in sorted(intervals):
        total += max(0, right - max(end, left))
        end = max(end, right)
    return total


def pages(page, total, current):
    # Match KOReader's page_stat view after a font or layout change. Never multiply reading time.
    require(1 <= page <= total and current > 0)
    first = (page - 1) * current // total + 1
    last = max(first, page * current // total)
    return first, last + 1


def title(value):
    require(isinstance(value, str))
    clean = "".join(" " if unicodedata.category(c) in ("Cc", "Cf") else c for c in value)
    return " ".join(clean.split()).encode()[:512].decode(errors="ignore").strip()


def aggregate(db, scope, observed):
    today = observed.date()
    since = midnight(today - timedelta(days=DAYS - 1))
    until = int(observed.timestamp())
    visits = db.execute("""
        SELECT s.id_book, b.title, b.pages, s.page, s.total_pages, s.start_time, s.duration
        FROM page_stat_data s JOIN book b ON b.id = s.id_book
        WHERE s.start_time >= ? AND s.start_time < ? AND s.duration > 0
        ORDER BY s.start_time, s.id_book, s.page LIMIT ?
    """, (since - 86400, until, MAX_VISITS + 1))
    groups = {}
    names = {}
    for index, (book, name, current, page, total, start, duration) in enumerate(visits):
        require(index < MAX_VISITS)
        if current is None:
            continue
        require(all(type(n) is int for n in (book, current, page, total, start, duration)))
        require(book > 0 and 0 < duration <= 86400)
        if not name or not page or not total or not current or page > total:
            continue
        if book not in names:
            names[book] = title(name)
        if not names[book]:
            continue
        span = pages(page, total, current)
        cursor, stop = max(start, since), min(start + duration, until)
        while cursor < stop:
            day = datetime.fromtimestamp(cursor).date()
            boundary = min(stop, midnight(day + timedelta(days=1)))
            require(boundary > cursor)
            times, seen = groups.setdefault((day, book), ([], []))
            times.append((cursor, boundary))
            seen.append(span)
            cursor = boundary
    rows = []
    for (day, book), (times, seen) in sorted(groups.items(), reverse=True)[:2000]:
        stamp = datetime.fromtimestamp(times[0][0], timezone.utc).isoformat(timespec="seconds")
        text = (f"Reading date · {day.isoformat()}\nReading time · {unique_length(times)} s\n"
                f"Distinct pages · {unique_length(seen)}")
        rows.append(dict(source="koreader", account=scope, id=f"{book}/{day.isoformat()}",
                         title=names[book], text=text, timestamp=stamp))
    return rows


def records(location):
    with directory(location) as folder, closing(sqlite3.connect(":memory:")) as db:
        root = identity(os.fstat(folder))[:2]
        scope = sha256(f"koreader/{root[0]}/{root[1]}".encode()).hexdigest()
        expected = stable_file(folder)
        db.deserialize(image(folder, expected))
        prepare(db)
        rows = aggregate(db, scope, datetime.now().astimezone())
        with directory(location) as current:
            require(identity(os.fstat(current))[:2] == root and stable_file(current) == expected)
        return rows
