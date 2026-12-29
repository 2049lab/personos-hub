"""Read only explicitly selected, synthetic Mi Band activity snapshots."""
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cases_gadgetbridge import NAME, database

spec = importlib.util.spec_from_file_location("band_scope", HERE.parent / "connectors/gadgetbridge/directory_scope.py")
band = importlib.util.module_from_spec(spec)
spec.loader.exec_module(band)
NOW = datetime(2026, 5, 20, 15, tzinfo=timezone.utc)


class Gadgetbridge(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name).resolve() / NAME
        self.folder.mkdir()
        self.file = self.folder / "Gadgetbridge.db"
        self.file.write_bytes(database(NOW))

    def read(self):
        return band.records(self.folder, NOW)

    def test_only_selected_device_and_seven_utc_days(self):
        row, = self.read()
        self.assertEqual(row["text"], "Steps: 80 · Samples: 2")
        self.assertEqual(row["id"], "steps-2026-05-19")
        self.assertEqual(row["timestamp"], "2026-05-19T12:01:00+00:00")
        self.assertRegex(row["account"], r"^[0-9a-f]{64}$")
        for marker in ("EXCLUDED", "02:00:00:00:00:AB", NAME, "HEART_RATE", "137 bpm"):
            self.assertNotIn(marker, json.dumps(row))
        self.file.write_bytes(database(NOW, "UPDATE MI_BAND_ACTIVITY_SAMPLE SET STEPS=40 WHERE STEPS=30"))
        revised, = self.read()
        self.assertEqual(revised["text"], "Steps: 90 · Samples: 2")
        for field in ("account", "id", "timestamp"):
            self.assertEqual(revised[field], row[field])

    def test_ambiguous_owner_wrong_device_and_malformed_data(self):
        for sql in (
                "INSERT INTO USER VALUES(8,'OTHER')",
                "UPDATE DEVICE SET TYPE_NAME='MIBAND8'",
                "DELETE FROM DEVICE WHERE _id=4",
                "UPDATE MI_BAND_ACTIVITY_SAMPLE SET USER_ID=8 WHERE STEPS=50",
                "UPDATE MI_BAND_ACTIVITY_SAMPLE SET STEPS=2000",
                "DROP TABLE USER; CREATE VIEW USER AS SELECT 2 AS _id"):
            with self.subTest(sql=sql), self.assertRaises((ValueError, sqlite3.Error)):
                self.file.write_bytes(database(NOW, sql))
                self.read()

    def test_last_day_inclusive_and_missing_step_values(self):
        start = int(datetime(2026, 5, 14, tzinfo=timezone.utc).timestamp())
        self.file.write_bytes(database(NOW, f"""
            DELETE FROM MI_BAND_ACTIVITY_SAMPLE;
            INSERT INTO MI_BAND_ACTIVITY_SAMPLE VALUES ({start - 60},4,2,0,20,3,0),
                ({start},4,2,0,0,3,0),({start + 60},4,2,0,-1,3,0);
        """))
        row, = self.read()
        self.assertEqual(row["id"], "steps-2026-05-14")
        self.assertEqual(row["text"], "Steps: 0 · Samples: 1")
        self.file.write_bytes(database(NOW, "DELETE FROM MI_BAND_ACTIVITY_SAMPLE"))
        self.assertEqual(self.read(), [])

    def test_missing_grant_links_and_incomplete_mirror(self):
        with self.assertRaises(ValueError):
            band.records(self.folder.parent, NOW)
        sidecar = self.folder / "Gadgetbridge.db-wal"
        sidecar.write_bytes(b"busy")
        with self.assertRaises(ValueError):
            self.read()
        sidecar.unlink()
        old = self.file.rename(self.folder / "other")
        self.file.symlink_to(old)
        with self.assertRaises(ValueError):
            self.read()
        self.file.unlink()
        os.link(old, self.file)
        with self.assertRaises(ValueError):
            self.read()
        self.file.unlink()
        self.file.write_bytes(old.read_bytes()[:1024])
        with self.assertRaises((ValueError, sqlite3.Error)):
            self.read()

    def test_mid_read_replacement_aborts_the_batch(self):
        original = band.summarize

        def replace(*args):
            replacement = self.folder / "incoming"
            replacement.write_bytes(database(NOW))
            replacement.replace(self.file)
            return original(*args)

        with patch.object(band, "summarize", replace), self.assertRaises(ValueError):
            self.read()


if __name__ == "__main__":
    unittest.main()
