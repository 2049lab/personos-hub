"""Read one stable metadata.db image without opening a book or running library SQL."""
from __future__ import annotations

from contextlib import closing, contextmanager
from hashlib import sha256
import os
from pathlib import Path
import sqlite3
import stat
import sys
import time
from uuid import UUID

DB = "metadata.db"
MAX_IMAGE = 128 * 1024 * 1024
MAX_BOOKS = 200
COLUMNS = {
    "library_id": {"uuid"},
    "books": {"id", "uuid", "title", "timestamp"},
    "authors": {"id", "name"},
    "books_authors_link": {"id", "author", "book"},
    "tags": {"id", "name"},
    "books_tags_link": {"id", "tag", "book"},
    "last_read_positions": {"book", "epoch", "user", "device", "cfi", "pos_frac", "format"},
    "annotations": {"book", "timestamp", "user_type", "user", "annot_type", "annot_data"},
}
OPTIONAL = {"last_read_positions", "annotations"}


@contextmanager
def directory(location: str):
    path = Path(location)
    if path.anchor != "/" or len(path.parts) < 3 or ".." in path.parts:
        raise ValueError()
    if sys.platform == "darwin" and path.parts[1] in ("tmp", "var"):
        path = Path("/private", *path.parts[1:])
    flags = os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW
    folder = os.open("/", flags)
    try:
        for part in path.parts[1:]:
            child = os.open(part, flags, dir_fd=folder)
            os.close(folder)
            folder = child
        yield folder
    finally:
        os.close(folder)


def fingerprint(info):
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
            or getattr(info, "st_flags", 0) & 0x40000000):
        raise ValueError()
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def inspect(folder):
    # Never follow a sidecar, replay an unfinished transaction or create a lock file.
    for suffix in ("-journal", "-wal", "-shm"):
        try:
            sidecar = os.stat(DB + suffix, dir_fd=folder, follow_symlinks=False)
        except FileNotFoundError:
            continue
        fingerprint(sidecar)
        if sidecar.st_size:
            raise ValueError()
    info = os.stat(DB, dir_fd=folder, follow_symlinks=False)
    if not 512 <= info.st_size <= MAX_IMAGE:
        raise ValueError()
    return fingerprint(info)


def read_image(folder, expected):
    fd = os.open(DB, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=folder)
    with os.fdopen(fd, "rb") as source:
        if fingerprint(os.fstat(fd)) != expected:
            raise ValueError()
        data = source.read(expected[2])
        if (len(data) != expected[2] or not data.startswith(b"SQLite format 3\0")
                or fingerprint(os.fstat(fd)) != expected or inspect(folder) != expected):
            raise ValueError()
    # deserialize cannot open WAL mode. There are no uncheckpointed frames here.
    if data[18:20] == b"\2\2":
        return data[:18] + b"\1\1" + data[20:]
    if data[18:20] != b"\1\1":
        raise ValueError()
    return data


def authorize(action, table, column, database, source):
    if action == sqlite3.SQLITE_SELECT:
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_FUNCTION and column in {
        "max", "sum", "strftime", "coalesce", "substr", "row_number", "json_valid",
        "json_extract", "json_type", "typeof",
    }:
        return sqlite3.SQLITE_OK
    if (action == sqlite3.SQLITE_READ and database == "main" and source in (None, "pos", "marks")
            and column in COLUMNS.get(table, ())):
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def configure(db):
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA trusted_schema=OFF")
    db.execute("PRAGMA query_only=ON")
    db.execute("PRAGMA temp_store=MEMORY")
    db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 2 * 1024 * 1024)
    deadline = time.monotonic() + 15
    db.set_progress_handler(lambda: int(time.monotonic() > deadline), 10000)
    if db.execute("PRAGMA application_id").fetchone()[0] not in (0, 0x63616C69):
        raise ValueError()
    definitions = dict(db.execute("SELECT name, sql FROM sqlite_master WHERE type IN ('table', 'view')"))
    for table, fields in COLUMNS.items():
        if table in OPTIONAL and table not in definitions:
            continue
        if not definitions.get(table, "").upper().startswith("CREATE TABLE "):
            raise ValueError()
        ordinary = {col["name"] for col in db.execute(f"PRAGMA table_xinfo({table})") if not col["hidden"]}
        if not fields <= ordinary:
            raise ValueError()
    db.set_authorizer(authorize)
    return definitions.keys()


# Only the desktop viewer writes this user/device pair. Exclude web users and other devices.
POSITIONS = """
    SELECT book, epoch, format, pos_frac,
           row_number() OVER (PARTITION BY book ORDER BY epoch DESC, format) AS seq
    FROM last_read_positions
    WHERE user='local' AND device='calibre-desktop-viewer' AND cfi<>''
      AND typeof(epoch) IN ('real','integer') AND epoch>0 AND epoch<=:now
      AND typeof(pos_frac) IN ('real','integer') AND pos_frac BETWEEN 0 AND 1
"""
# A deleted annotation can remain as a tombstone. Only SQLite examines its removed flag.
MARKS = """
    SELECT book, max(timestamp) AS recent, sum(annot_type='highlight') AS highlights,
           sum(annot_type='bookmark') AS bookmarks
    FROM annotations
    WHERE user_type='local' AND user='viewer' AND annot_type IN ('highlight','bookmark')
      AND typeof(timestamp) IN ('real','integer') AND timestamp>0 AND timestamp<=:now
      AND CASE WHEN json_valid(annot_data) THEN
          json_type(annot_data)='object' AND coalesce(json_extract(annot_data,'$.removed'),0)=0
          ELSE 0 END
    GROUP BY book
"""


def window(db, tables):
    positions = POSITIONS if "last_read_positions" in tables else (
        "SELECT NULL AS book, NULL AS epoch, NULL AS format, NULL AS pos_frac, NULL AS seq WHERE 0")
    marks = MARKS if "annotations" in tables else (
        "SELECT NULL AS book, NULL AS recent, NULL AS highlights, NULL AS bookmarks WHERE 0")
    # A recent position or annotation can bring an older title into the window.
    return db.execute(f"""
        WITH pos AS ({positions}), marks AS ({marks})
        SELECT b.id, b.uuid, substr(b.title,1,512) AS title, b.timestamp,
               p.epoch, p.format, p.pos_frac, m.recent, m.highlights, m.bookmarks
        FROM books b
        LEFT JOIN pos p ON p.book=b.id AND p.seq=1
        LEFT JOIN marks m ON m.book=b.id
        ORDER BY max(coalesce(CAST(strftime('%s', b.timestamp) AS INTEGER),0),
                     coalesce(p.epoch,0), coalesce(m.recent,0)) DESC, b.id DESC
        LIMIT :maximum
    """, {"now": time.time(), "maximum": MAX_BOOKS}).fetchall()


def labels(db, ids, field, cap):
    values = {book: [] for book in ids}
    slots = ",".join("?" for _ in ids)
    for book, name in db.execute(f"""
        SELECT l.book, substr(n.name,1,128)
        FROM books_{field}s_link l JOIN {field}s n ON n.id=l.{field}
        WHERE l.book IN ({slots}) ORDER BY l.book, l.id
    """, ids):
        if name and len(values[book]) < cap:
            values[book].append(name.replace("|", ",") if field == "author" else name)
    return values


def library(location):
    with directory(location) as folder, closing(sqlite3.connect(":memory:")) as db:
        initial = inspect(folder)
        db.deserialize(read_image(folder, initial))
        tables = configure(db)
        owner, = db.execute("SELECT uuid FROM library_id LIMIT 2").fetchall()
        account = sha256(f"calibre/{UUID(owner[0])}".encode()).hexdigest()
        books = window(db, tables)
        ids = [book["id"] for book in books]
        authors = labels(db, ids, "author", 8) if ids else {}
        tags = labels(db, ids, "tag", 16) if ids else {}
        with directory(location) as current:
            if not os.path.samestat(os.fstat(folder), os.fstat(current)) or inspect(current) != initial:
                raise ValueError()
        return account, books, authors, tags
