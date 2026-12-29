"""Verify reading-day accounting, identity, snapshot integrity and minimal data access."""
from __future__ import annotations

from contextlib import closing
from datetime import date, datetime, timedelta
import importlib.util
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
original = sys.path[:]
try:
    sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "shared/snapshots")]
    from cases_koreader import cases, database, reading_time
    spec = importlib.util.spec_from_file_location("koreader_scope", ROOT / "connectors/koreader/directory_scope.py")
    scope = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scope)
finally:
    sys.path[:] = original


class KOReaderTests(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name).resolve()
        self.folder = self.root / "settings"
        self.folder.mkdir()
        self.path = self.folder / "statistics.sqlite3"
        self.source = cases()["koreader"]["directory"]["statistics.sqlite3"]
        self.path.write_bytes(self.source)

    def test_round_trip_without_other_metadata_or_disk_effects(self):
        before = self.path.stat().st_mtime_ns
        rows = scope.records(self.folder)
        self.assertEqual(scope.records(self.folder), rows)
        self.assertEqual(len(rows), 2)
        by_title = {row["title"]: row for row in rows}
        self.assertIn("Reading time · 70 s", by_title["Seedling Atlas"]["text"])
        self.assertIn("Reading time · 45 s", by_title["River Map"]["text"])
        for row in rows:
            self.assertIn("Distinct pages · 2", row["text"])
        for secret in ("99999", "Omitted", "digest", str(self.folder)):
            self.assertNotIn(secret, str(rows))
        self.assertEqual(list(self.folder.iterdir()), [self.path])
        self.assertEqual(before, self.path.stat().st_mtime_ns)
        self.assertEqual(self.path.read_bytes(), self.source)

    def test_layout_mapping_and_union(self):
        self.assertEqual(scope.pages(4, 100, 200), (7, 9))
        self.assertEqual(scope.pages(4, 200, 100), (2, 3))
        self.assertEqual(scope.unique_length([(5, 7), (2, 6), (3, 4), (12, 18)]), 11)
        stamp = reading_time()
        self.path.write_bytes(database([(2, 1, stamp, 45, 100), (2, 2, stamp, 20, 200),
                                        (2, 3, stamp + 4, 13, 200), (2, 3, stamp + 70, 15, 200)]))
        row, = scope.records(self.folder)
        self.assertIn("Reading time · 60 s", row["text"])
        self.assertIn("Distinct pages · 3", row["text"])

    def test_clock_skew_does_not_add_future_reading(self):
        stamp = reading_time()
        with closing(sqlite3.connect(":memory:")) as db:
            db.deserialize(database([(1, 2, stamp, 40, 100), (2, 1, stamp + 35, 10, 200)]))
            scope.prepare(db)
            row, = scope.aggregate(db, "fixture", datetime.fromtimestamp(stamp + 25))
        self.assertIn("Reading time · 25 s", row["text"])

    def test_midnight_split(self):
        day = date.today() - timedelta(days=1)
        boundary = scope.midnight(day)
        self.path.write_bytes(database([(1, 1, boundary - 20, 35, 100)]))
        later, earlier = scope.records(self.folder)
        self.assertEqual(datetime.fromisoformat(later["timestamp"]).timestamp(), boundary)
        self.assertIn(day.isoformat(), later["text"])
        self.assertIn("Reading time · 15 s", later["text"])
        self.assertIn("Reading time · 20 s", earlier["text"])
        self.assertNotEqual(later["id"], earlier["id"])

    def test_window_and_placeholders(self):
        first = date.today() - timedelta(days=scope.DAYS - 1)
        boundary = scope.midnight(first)
        self.path.write_bytes(database([(1, 1, boundary - 50, 10, 100), (1, 1, boundary - 5, 12, 100),
                                        (1, 1, boundary, 0, 100), (1, 1, boundary + 2, 40, 0),
                                        (1, 1, scope.midnight(date.today() + timedelta(days=1)), 10, 100)]))
        row, = scope.records(self.folder)
        self.assertIn("Reading time · 7 s", row["text"])
        self.assertIn("Distinct pages · 1", row["text"])
        self.path.write_bytes(database([]))
        self.assertEqual(scope.records(self.folder), [])

    def test_synced_file_replacement_keeps_identity(self):
        old = {row["title"]: row for row in scope.records(self.folder)}["Seedling Atlas"]
        newer = self.root / "incoming"
        newer.write_bytes(database([(1, 7, reading_time() + 90, 80, 100)]))
        newer.replace(self.path)
        new, = scope.records(self.folder)
        self.assertEqual((old["account"], old["id"]), (new["account"], new["id"]))
        self.assertNotEqual(old["text"], new["text"])
        other = self.root / "different"
        other.mkdir()
        (other / self.path.name).write_bytes(self.path.read_bytes())
        other_row, = scope.records(other)
        self.assertNotEqual(new["account"], other_row["account"])

    def test_active_database_and_checkpointed_wal(self):
        image = self.source[:18] + b"\2\2" + self.source[20:]
        self.path.write_bytes(image)
        for suffix in ("-wal", "-journal"):
            sidecar = self.folder / (self.path.name + suffix)
            sidecar.write_bytes(b"pending")
            with self.assertRaises(ValueError):
                scope.records(self.folder)
            sidecar.unlink()
        self.assertEqual(len(scope.records(self.folder)), 2)
        self.assertEqual(self.path.read_bytes(), image)

    def test_denies_symlinks_hard_links_and_changed_folders(self):
        self.path.rename(self.root / "outside")
        self.path.symlink_to(self.root / "outside")
        with self.assertRaises(ValueError):
            scope.records(self.folder)
        self.path.unlink()
        os.link(self.root / "outside", self.path)
        with self.assertRaises(ValueError):
            scope.records(self.folder)
        self.path.unlink()
        self.path.write_bytes(self.source)
        link = self.root / "alias"
        link.symlink_to(self.folder, target_is_directory=True)
        with self.assertRaises(OSError):
            scope.records(link)
        self.folder.rename(self.root / "moved")
        with self.assertRaises(FileNotFoundError):
            scope.records(self.folder)

    def test_changes_during_query_are_not_published(self):
        original = scope.aggregate
        def replace_during_read(*args):
            rows = original(*args)
            self.path.rename(self.root / "old")
            self.path.write_bytes(self.source)
            return rows
        with patch.object(scope, "aggregate", side_effect=replace_during_read), self.assertRaises(ValueError):
            scope.records(self.folder)

    def test_denies_arbitrary_schema_notes_and_writes(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.deserialize(self.source)
            scope.prepare(db)
            for sql in ("SELECT authors FROM book", "SELECT notes FROM book", "DELETE FROM book"):
                with self.assertRaises(sqlite3.DatabaseError):
                    db.execute(sql)
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("CREATE TABLE page_stat_data(page INTEGER); CREATE VIEW book AS SELECT 1 AS id")
            self.path.write_bytes(db.serialize())
        with self.assertRaises(ValueError):
            scope.records(self.folder)

    def test_rejects_oversized_corrupt_or_excessive_input(self):
        with patch.object(scope, "MAX_BYTES", 4096), self.assertRaises(ValueError):
            scope.records(self.folder)
        with patch.object(scope, "MAX_VISITS", 1), self.assertRaises(ValueError):
            scope.records(self.folder)
        self.path.write_bytes(b"broken" * 1024)
        with self.assertRaises(ValueError):
            scope.records(self.folder)


if __name__ == "__main__":
    unittest.main()
