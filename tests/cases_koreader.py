"""Build a small synthetic KOReader reading-history database entirely in memory."""
from contextlib import closing
from datetime import date, datetime, time, timedelta
import sqlite3


SCHEMA = """
    PRAGMA user_version=20221111;
    CREATE TABLE book(
        id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, authors TEXT, notes INTEGER, last_open INTEGER,
        highlights INTEGER, pages INTEGER, series TEXT, language TEXT, md5 TEXT,
        total_read_time INTEGER, total_read_pages INTEGER
    );
    CREATE UNIQUE INDEX book_title_authors_md5 ON book(title, authors, md5);
    CREATE TABLE page_stat_data(
        id_book INTEGER, page INTEGER NOT NULL DEFAULT 0, start_time INTEGER NOT NULL DEFAULT 0,
        duration INTEGER NOT NULL DEFAULT 0, total_pages INTEGER NOT NULL DEFAULT 0,
        UNIQUE (id_book, page, start_time), FOREIGN KEY(id_book) REFERENCES book(id)
    );
    CREATE INDEX page_stat_data_start_time ON page_stat_data(start_time);
    INSERT INTO book(id, title, pages, authors, md5, total_read_time, notes)
        VALUES (1, 'Seedling Atlas', 100, 'Omitted author', 'not-a-digest', 99999, 99),
               (2, 'River Map', 200, 'Omitted author', 'other-digest', 99999, 99);
"""


def reading_time():
    return int(datetime.combine(date.today() - timedelta(days=1), time(12)).timestamp())


def database(visits):
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(SCHEMA)
        db.executemany("INSERT INTO page_stat_data VALUES (?,?,?,?,?)", visits)
        db.commit()
        return db.serialize()


def cases():
    stamp = reading_time()
    return {
        "koreader": dict(
            job=dict(account="local"),
            directory={
                "statistics.sqlite3": database([
                    (1, 5, stamp, 40, 100),
                    (1, 6, stamp + 30, 20, 100),
                    (1, 6, stamp + 60, 20, 100),
                    (2, 1, stamp + 100, 45, 100),
                ]),
                "settings.reader.lua": b"Omitted settings",
            },
            expected=["Seedling Atlas", "River Map", "Reading time · 70 s", "Reading time · 45 s", "Distinct pages · 2"],
        ),
    }
