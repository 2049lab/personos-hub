"""Build a fictional private catalogue in memory. No calibre installation required."""
from contextlib import closing
import sqlite3


def image(*, viewer=True, extra=""):
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
            PRAGMA application_id = 0x63616c69;
            CREATE TABLE library_id(id INTEGER PRIMARY KEY, uuid TEXT NOT NULL);
            INSERT INTO library_id VALUES (1,'00000000-0000-4000-8000-000000000001');
            CREATE TABLE books(id INTEGER PRIMARY KEY, uuid TEXT, title TEXT, timestamp TIMESTAMP, path TEXT);
            INSERT INTO books VALUES
                (1,'00000000-0000-4000-8000-000000000011','Garden Maps','2026-05-08 10:00:00+08:00','Private path'),
                (2,'00000000-0000-4000-8000-000000000012','Seed Atlas','2026-05-09 10:00:00','Private path');
            CREATE TABLE authors(id INTEGER PRIMARY KEY, name TEXT);
            INSERT INTO authors VALUES (1,'Fields| Robin'),(2,'A. Seed');
            CREATE TABLE books_authors_link(id INTEGER PRIMARY KEY, book INTEGER, author INTEGER);
            INSERT INTO books_authors_link VALUES (1,1,2),(2,1,1);
            CREATE TABLE tags(id INTEGER PRIMARY KEY, name TEXT);
            INSERT INTO tags VALUES (1,'Botany'),(2,'Maps');
            CREATE TABLE books_tags_link(id INTEGER PRIMARY KEY, book INTEGER, tag INTEGER);
            INSERT INTO books_tags_link VALUES (1,1,1),(2,1,2);
            CREATE TABLE comments(id INTEGER PRIMARY KEY, book INTEGER, text TEXT);
            INSERT INTO comments VALUES (1,1,'Private comment');
        """)
        if viewer:
            db.executescript("""
                CREATE TABLE last_read_positions(id INTEGER PRIMARY KEY, book INTEGER, format TEXT, user TEXT,
                    device TEXT, cfi TEXT, epoch REAL, pos_frac REAL);
                INSERT INTO last_read_positions VALUES
                    (1,1,'EPUB','local','calibre-desktop-viewer','Private CFI',1778457600,0.625),
                    (2,1,'PDF','local','calibre-desktop-viewer','Private CFI',1778371200,0.125),
                    (3,2,'EPUB','Private user','other','Private CFI',1778457600,0.875);
                CREATE TABLE annotations(id INTEGER PRIMARY KEY, book INTEGER, format TEXT, user_type TEXT,
                    user TEXT, timestamp REAL, annot_id TEXT, annot_type TEXT, annot_data TEXT, searchable_text TEXT);
                INSERT INTO annotations VALUES
                    (1,1,'EPUB','local','viewer',1778457000,'abc','highlight',
                     '{"notes":"Private note","highlighted_text":"Private passage"}','Private text'),
                    (2,1,'EPUB','local','viewer',1778457100,'Private title','bookmark',
                     '{"title":"Private title"}','Private text'),
                    (3,1,'EPUB','local','viewer',1778557200,'def','highlight','{"removed":true}',''),
                    (4,2,'EPUB','web','Private user',1778457200,'ghi','highlight','{}','Private text');
            """)
        db.executescript(extra)
        return db.serialize()


def cases():
    return {"calibre": dict(job=dict(account="local"), directory={"metadata.db": image()},
                            expected=["Garden Maps", "Seed Atlas", "Fields, Robin", "Botany",
                                      "EPUB 62.5%", "Highlights 1", "Bookmarks 1"])}
