"""Offline checks of a flattened calibre worker against disposable SQLite libraries."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "shared/snapshots")]
from cases_calibre import image
from publish import batch


class Calibre(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.library = self.root / "Private Library"
        self.library.mkdir()
        self.database = self.library / "metadata.db"
        manifest = json.loads((ROOT / "connectors/calibre/connector.json").read_bytes())
        self.assertEqual(manifest["permissions"], ["local-client", "selected-files"])
        self.assertEqual(manifest["collection"], ["scheduled"])
        for name, digest in manifest["runtime"]["files"].items():
            data = (ROOT / name).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest)
            (self.root / Path(name).name).write_bytes(data)

    def invoke(self, ok=True, **options):
        with TemporaryDirectory(dir=self.root) as dest:
            job = {"id": "calibre", "account": "local", "input": str(self.library),
                   "output": dest, **options}
            result = subprocess.run([sys.executable, "-IB", self.root / "collect.py"],
                                    cwd=dest, input=json.dumps(job).encode(), capture_output=True,
                                    env={"HOME": str(self.root), "PATH": ""}, timeout=10)
            self.assertEqual(result.stdout, b"")
            self.assertNotIn(b"Private", result.stderr)
            self.assertNotIn(b"Traceback", result.stderr)
            self.assertEqual(result.returncode, 0 if ok else 1, result.stderr)
            files = list(Path(dest).iterdir())
            if not ok or not files:
                self.assertFalse(files)
                return []
            self.assertEqual(files, [Path(dest) / "calibre.posfeed"])
            self.assertEqual(files[0].stat().st_mode & 0o777, 0o600)
            rows, account = batch(files[0].read_bytes())
            self.assertEqual(account[0], "calibre")
            self.assertNotIn("Private", str(rows))
            self.assertNotIn("00000000-0000", str(rows))
            return rows

    def test_date_evidence_and_scope(self):
        data = image()
        self.database.write_bytes(data)
        self.database.chmod(0o400)
        (self.library / "Private.epub").symlink_to(self.root / "nonexistent")
        before = self.database.stat().st_mtime_ns
        rows = self.invoke()
        self.assertEqual(rows, self.invoke())
        self.assertEqual(self.database.read_bytes(), data)
        self.assertEqual(self.database.stat().st_mtime_ns, before)
        self.assertEqual({x.name for x in self.library.iterdir()}, {"Private.epub", "metadata.db"})
        book, added = rows
        self.assertEqual(book["timestamp"], "2026-05-11T00:00:00Z")
        self.assertIn("2026-05-08T02:00:00Z", book["text"])
        self.assertIn("EPUB 62.5%", book["text"])
        self.assertNotIn("PDF", book["text"])
        self.assertIn("Highlights 1 · Bookmarks 1", book["text"])
        self.assertIn("A. Seed, Fields, Robin", book["text"])
        self.assertIn("Botany, Maps", book["text"])
        self.assertEqual(added["text"], "Seed Atlas\nAdded to library · 2026-05-09T10:00:00Z")
        self.assertNotIn("viewer", added["text"])

    def test_legacy_library_and_empty_results(self):
        self.database.write_bytes(image(viewer=False))
        rows = self.invoke()
        self.assertEqual([r["title"] for r in rows], ["Seed Atlas", "Garden Maps"])
        self.assertNotIn("position", str(rows))
        self.assertNotIn("Highlights", str(rows))
        self.database.write_bytes(image(extra="DELETE FROM books;"))
        self.assertEqual(self.invoke(), [])

    def test_annotation_updates_and_invalid_positions(self):
        self.database.write_bytes(image(extra="""
            UPDATE last_read_positions SET pos_frac=1.4 WHERE id=1;
            UPDATE last_read_positions SET cfi='' WHERE id=2;
            UPDATE annotations SET timestamp=1778544000 WHERE id=2;
            UPDATE annotations SET annot_data='not json' WHERE id=1;
        """))
        row = self.invoke()[0]
        self.assertEqual(row["timestamp"], "2026-05-12T00:00:00Z")
        self.assertIn("Highlights 0 · Bookmarks 1", row["text"])
        self.assertNotIn("position", row["text"])

    def test_move_edit_and_library_identity(self):
        self.database.write_bytes(image())
        before = self.invoke()[0]
        self.library = self.library.rename(self.root / "Moved")
        self.database = self.library / "metadata.db"
        self.database.write_bytes(image(extra="UPDATE books SET title='New title' WHERE id=1;"))
        after = self.invoke()[0]
        self.assertEqual(before["account"], after["account"])
        self.assertEqual(before["id"], after["id"])
        self.assertEqual(after["title"], "New title")
        self.database.write_bytes(image(extra="""
            UPDATE library_id SET uuid='00000000-0000-4000-8000-000000000222';
        """))
        self.assertNotEqual(before["account"], self.invoke()[0]["account"])

    def test_activity_window_and_limits(self):
        self.database.write_bytes(image(extra="""
            WITH RECURSIVE n(x) AS (SELECT 3 UNION ALL SELECT x+1 FROM n WHERE x<220)
            INSERT INTO books(id,uuid,title,timestamp)
            SELECT x, 'id-'||x, 'Book '||x, '2026-05-10 00:00:00' FROM n;
            WITH RECURSIVE n(x) AS (SELECT 3 UNION ALL SELECT x+1 FROM n WHERE x<30)
            INSERT INTO tags SELECT x, 'Category '||x FROM n;
            INSERT INTO books_tags_link SELECT id,1,id FROM tags WHERE id>2;
        """))
        rows = self.invoke()
        self.assertEqual(len(rows), 200)
        self.assertEqual(rows[0]["title"], "Garden Maps")
        self.assertEqual(rows[0]["text"].count("Category "), 14)
        self.assertNotIn("Seed Atlas", str(rows))

    def test_no_redirected_database_or_sidecars(self):
        other = self.root / "Private.db"
        other.write_bytes(image())
        self.database.symlink_to(other)
        self.invoke(False)
        self.database.unlink()
        os.link(other, self.database)
        self.invoke(False)
        self.database.unlink()
        self.database.write_bytes(image())
        link = self.root / "Alias"
        link.symlink_to(self.library, target_is_directory=True)
        self.invoke(False, input=str(link))
        for suffix in ("-wal", "-journal", "-shm"):
            sidecar = self.library / ("metadata.db" + suffix)
            sidecar.write_bytes(b"Private")
            self.invoke(False)
            sidecar.unlink()
            sidecar.symlink_to(other)
            self.invoke(False)
            sidecar.unlink()

    def test_reject_wrong_schema_invalid_owner_and_oversized_file(self):
        for payload in [b"junk" * 2048, image(extra="PRAGMA application_id = 42;"),
                        image(extra="DELETE FROM library_id;"),
                        image(extra="INSERT INTO library_id VALUES (2, 'bad');"),
                        image(extra="DROP TABLE authors; CREATE VIEW authors AS SELECT id,text AS name FROM comments;"),
                        image(extra="DROP TABLE annotations; CREATE VIEW annotations AS SELECT * FROM comments;")]:
            self.database.write_bytes(payload)
            self.invoke(False)
        with self.database.open("wb") as stream:
            stream.truncate(128 * 1024**2 + 1)
        self.invoke(False)

    def test_only_explicit_directory_grant(self):
        self.database.write_bytes(image())
        for changes in [dict(input="relative"), dict(input=str(self.database)), dict(account="unknown"),
                        dict(id="other"), dict(token="Private"), dict(output=str(self.library))]:
            self.invoke(False, **changes)


if __name__ == "__main__":
    unittest.main()
