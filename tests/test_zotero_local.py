"""Exercise a staged, read-only Zotero worker against synthetic images only."""
from __future__ import annotations

from contextlib import closing
from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch


def module(name, file):
    spec = spec_from_file_location(name, file)
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


HERE = Path(__file__).resolve().parent
reader = module("zotero_local_directory", HERE.parent / "connectors/zotero-local/directory_scope.py")
fixture = module("zotero_local_fixture", HERE / "cases_zotero_local.py")


class ZoteroLocalTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.base = Path(work.name).resolve()
        self.root = self.base / "Zotero"
        self.root.mkdir()
        self.db = self.root / reader.DB
        self.db.write_bytes(fixture.database())

    def read(self, commands=""):
        if commands:
            self.db.write_bytes(fixture.database(commands))
        return reader.records(self.root)

    def test_no_source_changes_no_attachments_or_private_text(self):
        (self.root / "storage").symlink_to(self.base)
        self.db.chmod(0o400)
        before = self.db.stat()
        raw = self.db.read_bytes()
        rows = self.read()
        self.assertEqual(rows, self.read())
        self.assertEqual(len(rows), 1)
        self.assertEqual(before.st_mtime_ns, self.db.stat().st_mtime_ns)
        self.assertEqual(raw, self.db.read_bytes())
        self.assertEqual({f.name for f in self.root.iterdir()}, {reader.DB, "storage"})
        self.assertNotIn(str(self.base), str(rows))
        self.assertNotIn("EXCLUDED", str(rows))
        row = rows[0]
        self.assertEqual(row["timestamp"], "2025-04-01T00:00:00+00:00")
        self.assertIn("Last annotation change: 2025-03-01", row["text"])
        self.assertIn("Annotations: 1 · Highlights: 1 · Notes: 0", row["text"])
        self.assertIn("Authors: Robin Lake", row["text"])

    def test_legacy_library_does_not_invent_reading_activity(self):
        rows = self.read("ALTER TABLE itemAttachments DROP COLUMN lastRead;")
        self.assertNotIn("Last read", rows[0]["text"])
        self.assertEqual(rows[0]["timestamp"], "2025-03-01T08:00:00+00:00")

    def test_deleted_annotation_and_deleted_or_foreign_attachments(self):
        for extra in ("INSERT INTO deletedItems VALUES(12);", "UPDATE items SET libraryID=8 WHERE itemID=12;"):
            with self.subTest(extra=extra):
                row = self.read(extra)[0]
                self.assertNotIn("Last read", row["text"])
                self.assertNotIn("Annotations", row["text"])
                self.assertEqual(row["timestamp"], "2025-02-10T08:00:00+00:00")
        for extra in ("INSERT INTO deletedItems VALUES(13);", "UPDATE items SET libraryID=8 WHERE itemID=13;"):
            row = self.read(extra)[0]
            self.assertNotIn("Annotations", row["text"])
            self.assertIn("Last read", row["text"])

    def test_updates_keep_identity_and_directories_are_separate(self):
        first = self.read()[0]
        after = self.read("UPDATE itemDataValues SET value='Wetland birds, revised' WHERE valueID=1;")[0]
        self.assertNotEqual(first["title"], after["title"])
        self.assertEqual((first["account"], first["id"]), (after["account"], after["id"]))
        other = self.base / "Other"
        other.mkdir()
        (other / reader.DB).write_bytes(fixture.database())
        self.assertNotEqual(reader.records(other)[0]["account"], first["account"])

    def test_exact_personal_library_required_and_empty_is_valid(self):
        for extra in ("DELETE FROM libraries WHERE type='user';", "INSERT INTO libraries VALUES(42,'user');"):
            self.assertRaises(ValueError, self.read, extra)
        self.assertEqual(self.read("INSERT INTO deletedItems VALUES(11);"), [])

    def test_aliases_cannot_select_private_columns(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.deserialize(fixture.database())
            reader.extract(db, "synthetic")
            for sql in ("SELECT comment FROM itemAnnotations", "SELECT text FROM itemAnnotations",
                        "SELECT path FROM itemAttachments", "SELECT note FROM itemNotes", "DELETE FROM items"):
                with self.subTest(sql=sql), self.assertRaises(sqlite3.DatabaseError):
                    db.execute(sql)
        self.assertRaises(ValueError, self.read, """
            ALTER TABLE itemDataValues RENAME TO originalValues;
            CREATE VIEW itemDataValues AS SELECT itemID AS valueID, comment AS value FROM itemAnnotations;
        """)

    def test_links_missing_file_and_parent_traversal(self):
        link = self.base / "shortcut"
        link.symlink_to(self.root)
        outside = self.base / "other.sqlite"
        self.db.rename(outside)
        self.assertRaises(OSError, self.read)
        os.link(outside, self.db)
        self.assertRaises(ValueError, self.read)
        self.db.unlink()
        self.db.symlink_to(outside)
        self.assertRaises(ValueError, self.read)
        self.db.unlink()
        outside.rename(self.db)
        for path in (self.root / ".." / "Zotero", "Zotero", link, self.db):
            with self.subTest(path=path), self.assertRaises((ValueError, OSError)):
                reader.records(path)

    def test_unstable_image_and_changed_directories_fail_closed(self):
        original = reader.extract

        def substitute(db, identity):
            self.root.rename(self.base / "renamed")
            self.root.mkdir()
            self.db.write_bytes(fixture.database())
            return original(db, identity)

        with patch.object(reader, "extract", substitute):
            self.assertRaises(ValueError, self.read)

    def test_wait_for_writer_and_checkpointed_wal(self):
        for suffix in ("-wal", "-journal"):
            marker = self.root / (reader.DB + suffix)
            marker.write_bytes(b"active write" * 80)
            self.assertRaises(ValueError, self.read)
            marker.unlink()
        sidecar = self.root / (reader.DB + "-shm")
        sidecar.symlink_to(self.db)
        self.assertRaises(ValueError, self.read)
        sidecar.unlink()
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("PRAGMA journal_mode=WAL").fetchone()[0], "wal")
        before = self.db.read_bytes()
        self.assertEqual(before[18:20], b"\x02\x02")
        self.assertEqual(len(self.read()), 1)
        self.assertEqual(before, self.db.read_bytes())
        self.assertEqual(list(self.root.iterdir()), [self.db])

    def test_large_and_non_zotero_files_rejected(self):
        with patch.object(reader, "MAX_IMAGE", 2048):
            self.assertRaises(ValueError, self.read)
        self.db.write_bytes(bytes(4096))
        self.assertRaises(ValueError, self.read)
        self.assertRaises(ValueError, self.read, "DROP TABLE itemAnnotations;")

    def test_order_and_window_are_stable(self):
        with closing(sqlite3.connect(self.db)) as db:
            for i in range(200):
                key = f"B{i:07d}"
                db.execute("INSERT INTO items VALUES(?,1,3,?,'2025-01-01 00:00:00','2025-02-01 00:00:00')",
                           (i + 100, key))
                db.execute("INSERT INTO itemData VALUES(?,1,1)", (i + 100,))
            db.commit()
        rows = self.read()
        self.assertEqual(len(rows), reader.MAX_RECORDS)
        self.assertEqual(rows[0]["id"], "ABCD2345")
        self.assertEqual(rows[1]["id"], "B0000000")
        self.assertEqual(rows, self.read())
