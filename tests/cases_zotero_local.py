"""Build a tiny synthetic library in memory for the installed directory worker."""
from __future__ import annotations

from contextlib import closing
import sqlite3

SCHEMA = """
    CREATE TABLE libraries(libraryID INTEGER PRIMARY KEY, type TEXT);
    CREATE TABLE items(itemID INTEGER PRIMARY KEY, itemTypeID INT, libraryID INT, key TEXT, dateAdded TEXT, dateModified TEXT);
    CREATE TABLE itemTypes(itemTypeID INTEGER PRIMARY KEY, typeName TEXT);
    CREATE TABLE deletedItems(itemID INTEGER PRIMARY KEY);
    CREATE TABLE fields(fieldID INTEGER PRIMARY KEY, fieldName TEXT);
    CREATE TABLE itemDataValues(valueID INTEGER PRIMARY KEY, value TEXT);
    CREATE TABLE itemData(itemID INT, fieldID INT, valueID INT);
    CREATE TABLE itemCreators(itemID INT, creatorID INT, creatorTypeID INT, orderIndex INT);
    CREATE TABLE creators(creatorID INTEGER PRIMARY KEY, firstName TEXT, lastName TEXT);
    CREATE TABLE creatorTypes(creatorTypeID INTEGER PRIMARY KEY, creatorType TEXT);
    CREATE TABLE itemAttachments(itemID INTEGER PRIMARY KEY, parentItemID INT, path TEXT, lastRead INT);
    CREATE TABLE itemAnnotations(itemID INTEGER PRIMARY KEY, parentItemID INT, type INT, isExternal INT, text TEXT, comment TEXT);
    CREATE TABLE itemNotes(itemID INTEGER PRIMARY KEY, note TEXT);
    INSERT INTO libraries VALUES (3,'user'),(8,'group');
    INSERT INTO itemTypes VALUES (1,'book'),(2,'attachment'),(3,'annotation'),(4,'note');
    INSERT INTO items VALUES
        (11,1,3,'ABCD2345','2025-02-01 00:00:00','2025-02-10 08:00:00'),
        (12,2,3,'ABCD2346','2025-02-01 00:00:00','2025-02-10 08:00:00'),
        (13,3,3,'ABCD2347','2025-02-01 00:00:00','2025-03-01 08:00:00'),
        (14,3,3,'ABCD2348','2025-02-01 00:00:00','2025-04-01 08:00:00'),
        (15,1,8,'ABCD2349','2025-02-01 00:00:00','2025-02-10 08:00:00'),
        (16,4,3,'ABCD2352','2025-02-01 00:00:00','2025-02-10 08:00:00'),
        (17,1,3,'ABCD2353','2025-02-01 00:00:00','2025-02-10 08:00:00');
    INSERT INTO deletedItems VALUES (17);
    INSERT INTO fields VALUES (1,'title'),(2,'DOI'),(3,'abstractNote'),(4,'url');
    INSERT INTO itemDataValues VALUES (1,'Wetland birds'),(2,'10.0000/example'),(3,'EXCLUDED');
    INSERT INTO itemData VALUES (11,1,1),(11,2,2),(11,3,3),(11,4,3),(12,1,3),(15,1,3),(16,1,3),(17,1,3);
    INSERT INTO creators VALUES (21,'Robin','Lake'),(22,'EXCLUDED','Editor');
    INSERT INTO creatorTypes VALUES (1,'author'),(2,'editor');
    INSERT INTO itemCreators VALUES (11,21,1,0),(11,22,2,1);
    INSERT INTO itemAttachments VALUES (12,11,'storage:EXCLUDED.pdf',1743465600);
    INSERT INTO itemAnnotations VALUES (13,12,1,0,'EXCLUDED quote','EXCLUDED comment'),(14,12,2,1,NULL,'EXCLUDED external');
    INSERT INTO itemNotes VALUES (16,'EXCLUDED private note');
"""


def database(extra=""):
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(SCHEMA + extra)
        return db.serialize()


def cases():
    return {"zotero-local": dict(job=dict(account="local"), directory={"zotero.sqlite": database()},
                                 expected=["Wetland birds", "Robin Lake", "Last read: 2025-04-01", "Annotations: 1"])}
