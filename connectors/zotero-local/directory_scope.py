"""Read a stable Zotero image without opening the live database through SQLite."""
from __future__ import annotations

from contextlib import closing, contextmanager
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import re
import sqlite3
import stat
import sys
import time
import unicodedata

MAX_IMAGE = 128 * 1024 * 1024
MAX_RECORDS = 150
DB = "zotero.sqlite"
TYPES = ("book", "bookSection", "conferencePaper", "journalArticle", "magazineArticle",
         "newspaperArticle", "preprint", "report", "thesis", "webpage", "document", "manuscript")
COLUMNS = {
    "libraries": {"libraryID", "type"},
    "items": {"itemID", "itemTypeID", "libraryID", "key", "dateAdded", "dateModified"},
    "deletedItems": {"itemID"},
    "itemTypes": {"itemTypeID", "typeName"},
    "itemData": {"itemID", "fieldID", "valueID"},
    "fields": {"fieldID", "fieldName"},
    "itemDataValues": {"valueID", "value"},
    "itemCreators": {"itemID", "creatorID", "creatorTypeID", "orderIndex"},
    "creatorTypes": {"creatorTypeID", "creatorType"},
    "creators": {"creatorID", "firstName", "lastName"},
    "itemAttachments": {"itemID", "parentItemID", "lastRead"},
    "itemAnnotations": {"itemID", "parentItemID", "type", "isExternal"},
}


def identity(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


@contextmanager
def directory(location):
    path = Path(location)
    if path.anchor != "/" or len(path.parts) < 3 or ".." in path.parts:
        raise ValueError()
    if sys.platform == "darwin" and path.parts[1] in ("tmp", "var"):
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


def plain_file(info):
    return stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and not (getattr(info, "st_flags", 0) & 0x40000000)


def check_sidecars(folder):
    # Uncheckpointed WAL frames or a hot journal require SQLite recovery. Wait for Zotero.
    for suffix in ("-journal", "-wal", "-shm"):
        name = DB + suffix
        try:
            info = os.stat(name, dir_fd=folder, follow_symlinks=False)
        except FileNotFoundError:
            continue
        if not plain_file(info) or (suffix == "-wal" and info.st_size):
            raise ValueError()
        if suffix == "-journal" and info.st_size:
            fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
            with os.fdopen(fd, "rb") as journal:
                if identity(os.fstat(fd)) != identity(info) or journal.read(8) != bytes(8):
                    raise ValueError()


def read_image(folder):
    before = os.stat(DB, dir_fd=folder, follow_symlinks=False)
    if not plain_file(before) or not 512 <= before.st_size <= MAX_IMAGE:
        raise ValueError()
    check_sidecars(folder)
    fd = os.open(DB, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
    with os.fdopen(fd, "rb") as source:
        if identity(os.fstat(fd)) != identity(before):
            raise ValueError()
        data = source.read(before.st_size)
        if (len(data) != before.st_size or identity(os.fstat(fd)) != identity(before)
                or not data.startswith(b"SQLite format 3\0") or data[18:20] not in (b"\1\1", b"\2\2")):
            raise ValueError()
    check_sidecars(folder)
    # SQLite deserialize requires rollback format even for a fully checkpointed WAL file.
    if data[18:20] == b"\2\2":
        data = data[:18] + b"\1\1" + data[20:]
    return data, identity(before)


def authorize(action, table, column, database, source):
    if action == sqlite3.SQLITE_SELECT:
        return sqlite3.SQLITE_OK
    if action == sqlite3.SQLITE_FUNCTION and column in ("max", "sum", "count", "coalesce", "strftime", "substr"):
        return sqlite3.SQLITE_OK
    # SQLite also reports table existence checks with an empty column, e.g. NOT EXISTS.
    if action == sqlite3.SQLITE_READ and table in COLUMNS and (
            column == "" or (database == "main" and column in COLUMNS[table])):
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def verify_schema(db):
    tables = {name for name, in db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND sql LIKE 'CREATE TABLE %'")}
    if not COLUMNS.keys() <= tables:
        raise ValueError()
    attachment_fields = {row[1] for row in db.execute("PRAGMA table_info(itemAttachments)")}
    return "lastRead" in attachment_fields


def window(db, library, has_last_read):
    # Include attachment/annotation activity even if Zotero left the parent date unchanged.
    read_time = "a.lastRead" if has_last_read else "NULL"
    sql = f"""
        WITH mine AS (
            SELECT i.itemID, i.key, t.typeName, i.dateAdded, i.dateModified
            FROM items i JOIN itemTypes t ON t.itemTypeID=i.itemTypeID
            WHERE i.libraryID=? AND NOT EXISTS (SELECT 1 FROM deletedItems d WHERE d.itemID=i.itemID)
        ), attachments AS (
            SELECT a.itemID, a.parentItemID, {read_time} AS lastRead
            FROM itemAttachments a JOIN mine m ON m.itemID=a.itemID AND m.typeName='attachment'
        ), annotations AS (
            SELECT n.itemID, n.parentItemID, n.type, m.dateModified
            FROM itemAnnotations n JOIN mine m ON m.itemID=n.itemID
            WHERE m.typeName='annotation' AND n.isExternal=0
        ), activity AS (
            SELECT a.parentItemID, max(a.lastRead) AS lastRead,
                   count(n.itemID) AS annotations, sum(n.type=1) AS highlights,
                   sum(n.type=2) AS notes, max(n.dateModified) AS lastAnnotation
            FROM attachments a
            LEFT JOIN annotations n ON n.parentItemID=a.itemID
            GROUP BY a.parentItemID
        )
        SELECT i.itemID, i.key, i.typeName, i.dateAdded, i.dateModified, a.lastRead,
               a.annotations, a.highlights, a.notes, a.lastAnnotation,
               max(i.dateAdded, i.dateModified, coalesce(a.lastAnnotation, ''),
                   coalesce(strftime('%Y-%m-%d %H:%M:%S', a.lastRead, 'unixepoch'), '')) AS recent
        FROM mine i LEFT JOIN activity a ON a.parentItemID=i.itemID
        WHERE i.typeName IN ({','.join('?' for _ in TYPES)})
        ORDER BY recent DESC, i.key LIMIT ?
    """
    return db.execute(sql, (library, *TYPES, MAX_RECORDS)).fetchall()


def clean(value, size):
    if not value:
        return ""
    text = "".join(" " if unicodedata.category(c) in ("Cc", "Cf") else c for c in value)
    return " ".join(text.split()).encode()[:size].decode(errors="ignore").strip()


def bibliography(db, ids):
    fields = {item: {} for item in ids}
    authors = {item: [] for item in ids}
    slots = ",".join("?" for _ in ids)
    for item, field, value in db.execute(f"""
        SELECT d.itemID, f.fieldName, substr(v.value,1,1024)
        FROM itemData d JOIN fields f ON f.fieldID=d.fieldID
        JOIN itemDataValues v ON v.valueID=d.valueID
        WHERE d.itemID IN ({slots}) AND f.fieldName IN ('title','publicationTitle','date','DOI')
    """, ids):
        fields[item][field] = clean(value, 512)
    for item, first, last in db.execute(f"""
        SELECT a.itemID, substr(c.firstName,1,128), substr(c.lastName,1,128)
        FROM itemCreators a JOIN creators c ON c.creatorID=a.creatorID
        JOIN creatorTypes t ON t.creatorTypeID=a.creatorTypeID
        WHERE a.itemID IN ({slots}) AND t.creatorType='author'
        ORDER BY a.itemID, a.orderIndex, a.creatorID
    """, ids):
        name = clean((first or "") + " " + (last or ""), 180)
        if name and len(authors[item]) < 8:
            authors[item].append(name)
    return fields, authors


def utc(value):
    if type(value) is int:
        stamp = datetime.fromtimestamp(value, timezone.utc)
    else:
        stamp = datetime.strptime(value, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    return stamp.isoformat(timespec="seconds")


def extract(db, directory_id):
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA trusted_schema=OFF")
    db.execute("PRAGMA temp_store=MEMORY")
    db.execute("PRAGMA query_only=ON")
    deadline = time.monotonic() + 12
    db.set_progress_handler(lambda: int(time.monotonic() > deadline), 10000)
    has_last_read = verify_schema(db)
    db.set_authorizer(authorize)
    owners = db.execute("SELECT libraryID FROM libraries WHERE type='user' LIMIT 2").fetchall()
    if len(owners) != 1 or type(owners[0][0]) is not int or owners[0][0] <= 0:
        raise ValueError()
    library = owners[0][0]
    account = hashlib.sha256(f"zotero-local/{directory_id}/{library}".encode()).hexdigest()
    recent = window(db, library, has_last_read)
    if not recent:
        return []
    fields, authors = bibliography(db, [item["itemID"] for item in recent])
    records = []
    for row in recent:
        item, key = row["itemID"], row["key"]
        if not re.fullmatch(r"[A-Z0-9]{8}", key):
            raise ValueError()
        values = fields[item]
        title = values.get("title")
        if not title:
            continue
        lines = [title, "Type: " + row["typeName"]]
        if authors[item]:
            lines.append("Authors: " + ", ".join(authors[item]))
        for field, label in (("publicationTitle", "Publication"), ("date", "Date"), ("DOI", "DOI")):
            if values.get(field):
                lines.append(f"{label}: {values[field]}")
        lines.extend(["Added: " + utc(row["dateAdded"]), "Modified: " + utc(row["dateModified"])])
        if row["lastRead"] and row["lastRead"] > 0:
            lines.append("Last read: " + utc(row["lastRead"]))
        if row["annotations"]:
            lines.append(f"Annotations: {row['annotations']} · Highlights: {row['highlights']} · Notes: {row['notes']}")
            lines.append("Last annotation change: " + utc(row["lastAnnotation"]))
        records.append(dict(source="zotero-local", account=account, id=key, title=title,
                            text="\n".join(lines), timestamp=utc(row["recent"])))
    return records


def records(location):
    with directory(location) as folder, closing(sqlite3.connect(":memory:")) as db:
        root = identity(os.fstat(folder))[:2]
        data, original = read_image(folder)
        db.deserialize(data)
        del data
        rows = extract(db, root)
        with directory(location) as current:
            if (identity(os.fstat(current))[:2] != root or
                    identity(os.stat(DB, dir_fd=current, follow_symlinks=False)) != original):
                raise ValueError()
            check_sidecars(current)
        return rows
