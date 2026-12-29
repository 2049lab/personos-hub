"""Read one paired Mi Band from a stable, automatically mirrored activity database."""
from __future__ import annotations

from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
import hashlib
import os
from pathlib import Path
import re
import sqlite3
import stat
import sys
import time

DB = "Gadgetbridge.db"
MAX_BYTES = 128 * 1024 * 1024
MODELS = {"MIBAND", "MIBAND2", "MIBAND3", "MIBAND4", "MIBAND5", "MIBAND6"}
COLUMNS = {
    "USER": {"_id"},
    "DEVICE": {"_id", "IDENTIFIER", "TYPE_NAME"},
    "MI_BAND_ACTIVITY_SAMPLE": {"TIMESTAMP", "STEPS", "USER_ID", "DEVICE_ID"},
}


@contextmanager
def directory(path):
    if path.anchor != "/" or ".." in path.parts:
        raise ValueError()
    if sys.platform == "darwin" and path.parts[1] in ("tmp", "var"):
        path = Path("/private", *path.parts[1:])
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open("/", flags)
    try:
        for part in path.parts[1:]:
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


def identity(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def inspect(folder):
    for suffix in ("-wal", "-journal", "-shm"):
        try:
            os.stat(DB + suffix, dir_fd=folder, follow_symlinks=False)
        except FileNotFoundError:
            continue
        raise ValueError()
    info = os.stat(DB, dir_fd=folder, follow_symlinks=False)
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not 512 <= info.st_size <= MAX_BYTES
            or getattr(info, "st_flags", 0) & 0x40000000):
        raise ValueError()
    return identity(info)


def image(folder, expected):
    fd = os.open(DB, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=folder)
    with os.fdopen(fd, "rb") as handle:
        if identity(os.fstat(fd)) != expected:
            raise ValueError()
        data = handle.read(expected[2])
        if (len(data) != expected[2] or identity(os.fstat(fd)) != expected
                or not data.startswith(b"SQLite format 3\0") or data[18:20] not in (b"\1\1", b"\2\2")):
            raise ValueError()
    # A standalone, checkpointed WAL image must use rollback mode for SQLite deserialize.
    return data if data[18:20] == b"\1\1" else data[:18] + b"\1\1" + data[20:]


def allowed(action, table, column, schema, source):
    if action == sqlite3.SQLITE_SELECT:
        return sqlite3.SQLITE_OK
    if (action == sqlite3.SQLITE_READ and table in COLUMNS and source is None
            and (column == "" or (schema == "main" and column in COLUMNS[table]))):
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def configure(db):
    deadline = time.monotonic() + 4
    db.set_progress_handler(lambda: int(time.monotonic() > deadline), 5000)
    db.execute("PRAGMA trusted_schema=OFF")
    db.execute("PRAGMA query_only=ON")
    db.execute("PRAGMA temp_store=MEMORY")
    tables = {row[0] for row in db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND sql LIKE 'CREATE TABLE %'")}
    if not COLUMNS.keys() <= tables or db.execute("PRAGMA quick_check(1)").fetchone() != ("ok",):
        raise ValueError()
    db.set_authorizer(allowed)


def selected(db, address):
    users = db.execute('SELECT "_id" FROM "USER" LIMIT 2').fetchall()
    devices = db.execute('SELECT "_id", TYPE_NAME FROM DEVICE WHERE IDENTIFIER = ? COLLATE NOCASE LIMIT 2',
                         (address,)).fetchall()
    if len(users) != 1 or len(devices) != 1 or devices[0][1] not in MODELS:
        raise ValueError()
    user, device = users[0][0], devices[0][0]
    if any(type(i) is not int or i <= 0 for i in (user, device)):
        raise ValueError()
    return user, device


def summarize(db, address, now):
    user, device = selected(db, address)
    owner = hashlib.sha256(f"gadgetbridge\0{address}\0{user}".encode()).hexdigest()
    today = now.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    start, end = int((today - timedelta(days=6)).timestamp()), int(now.timestamp())
    samples = db.execute("""
        SELECT TIMESTAMP, USER_ID, STEPS FROM MI_BAND_ACTIVITY_SAMPLE
        WHERE DEVICE_ID=? AND TIMESTAMP BETWEEN ? AND ? ORDER BY TIMESTAMP LIMIT 20001
    """, (device, start, end))
    days = {}
    previous = None
    for number, (stamp, wearer, steps) in enumerate(samples, 1):
        if (number > 20000 or type(stamp) is not int or stamp == previous or type(wearer) is not int
                or wearer != user or type(steps) is not int or not -1 <= steps <= 600):
            raise ValueError()
        previous = stamp
        if steps < 0:  # Missing sample
            continue
        instant = datetime.fromtimestamp(stamp, timezone.utc)
        day = instant.date().isoformat()
        total, count, _ = days.get(day, (0, 0, None))
        days[day] = total + steps, count + 1, instant
    return [dict(source="gadgetbridge", account=owner, id="steps-" + day,
                 title=f"Mi Band · {day} UTC", text=f"Steps: {total} · Samples: {count}",
                 timestamp=last.isoformat()) for day, (total, count, last) in days.items()]


def records(location, now=None):
    path = Path(location)
    match = re.fullmatch(r"Gadgetbridge-([a-fA-F0-9]{12})", path.name)
    if not match or match[1].lower() in ("0" * 12, "f" * 12):
        raise ValueError()
    address = bytes.fromhex(match[1]).hex(":").upper()
    with directory(path) as folder, closing(sqlite3.connect(":memory:")) as db:
        version = inspect(folder)
        db.deserialize(image(folder, version))
        configure(db)
        rows = summarize(db, address, now or datetime.now(timezone.utc))
        with directory(path) as current:
            if not os.path.samestat(os.fstat(folder), os.fstat(current)) or inspect(current) != version:
                raise ValueError()
        return rows
