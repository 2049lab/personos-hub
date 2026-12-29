"""Fictional Android backup containing two bands and exactly one owner."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
import sqlite3

NAME = "Gadgetbridge-0200000000ab"
SCHEMA = """
    CREATE TABLE USER (_id INTEGER PRIMARY KEY, NAME TEXT);
    CREATE TABLE DEVICE (_id INTEGER PRIMARY KEY, IDENTIFIER TEXT UNIQUE, TYPE_NAME TEXT);
    CREATE TABLE MI_BAND_ACTIVITY_SAMPLE (
        TIMESTAMP INTEGER, DEVICE_ID INTEGER, USER_ID INTEGER, RAW_INTENSITY INTEGER,
        STEPS INTEGER, RAW_KIND INTEGER, HEART_RATE INTEGER, PRIMARY KEY (TIMESTAMP, DEVICE_ID));
    INSERT INTO USER VALUES (2, 'EXCLUDED');
    INSERT INTO DEVICE VALUES (4, '02:00:00:00:00:AB','MIBAND5'),(7,'02:00:00:00:00:FE','MIBAND4');
"""


def database(now, extra=""):
    noon = int((now - timedelta(days=1)).replace(hour=12, minute=0, second=0, microsecond=0).timestamp())
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(SCHEMA)
        db.executemany("INSERT INTO MI_BAND_ACTIVITY_SAMPLE VALUES (?,?,2,10,?,3,137)", [
            (noon, 4, 50), (noon + 60, 4, 30), (noon + 120, 4, -1), (noon, 7, 91),
            (noon - 7 * 86400, 4, 92), (noon + 3 * 86400, 4, 93),
        ])
        db.executescript(extra)
        return db.serialize()


def cases():
    return {"gadgetbridge": dict(job=dict(account="local"), directoryName=NAME,
                                 directory={"Gadgetbridge.db": database(datetime.now(timezone.utc))},
                                 expected=["Mi Band", "Steps: 80 · Samples: 2"])}
