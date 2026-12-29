"""Check task edits and the directory grant using only temporary planner files."""
from datetime import datetime, timedelta, timezone
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
original = sys.path[:]
try:
    sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "shared/snapshots")]
    from cases_vnote import HEADER, cases, item, meta
    import publish
    spec = importlib.util.spec_from_file_location("vnote_directory", ROOT / "connectors/vnote/directory_scope.py")
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
finally:
    sys.path[:] = original

CREATED = "2026-01-01T09:30:00.000+08:00"
PAST = "2025-03-25T00:00:00Z"
RECENT = (datetime.now(timezone.utc) - timedelta(minutes=30)).isoformat(timespec="milliseconds")


class VNoteTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.folder = self.base / "Plans"
        self.folder.mkdir()
        self.path = self.folder / "Planner.todo"

    def rows(self):
        feed = reader.snapshot(self.folder)
        return publish.batch(feed)[0] if feed else []

    def write(self, body):
        self.path.write_bytes(("\ufeff" + HEADER + body).replace("\n", "\r\n").encode())

    def test_native_metadata_and_privacy(self):
        self.path.write_bytes(cases()["vnote"]["directory"]["Planner.todo"])
        rows = self.rows()
        self.assertEqual(len(rows), 2)
        pending = next(row for row in rows if row["title"] == "Label seeds")
        self.assertIn("待办 · 重要 · 截止 2027-04-20", pending["text"])
        content = json.dumps(rows)
        for excluded in ("Hidden", "Planner", "rose-id", "seed-id", str(self.folder)):
            self.assertNotIn(excluded, content)

    def test_edit_move_archive_and_reopen_use_same_key(self):
        fields = dict(id="stable", createdAt=CREATED)
        self.write(item("Plan", due="2027-01-15", **fields))
        first, = self.rows()
        self.assertEqual(first["timestamp"], "2026-01-01T01:30:00+00:00")
        self.write(item("Revised", checked=True, completedAt=RECENT, due="2027-02-12", **fields))
        self.path = self.path.rename(self.folder / "Plan.archived.todo")
        second, = self.rows()
        self.assertEqual(second["title"], "Revised")
        self.assertIn("已完成 · 截止 2027-02-12", second["text"])
        self.assertEqual(second["timestamp"], datetime.fromisoformat(RECENT).isoformat(timespec="seconds"))
        self.write(item("Open", myDay="2027-02-01", **fields))
        third, = self.rows()
        self.assertIn("待办 · 我的一天 2027-02-01", third["text"])
        self.assertNotIn("已完成", third["text"])
        self.assertEqual({first["id"], second["id"], third["id"]}, {first["id"]})

    def test_ignore_legacy_tasks_old_completions_and_nested_examples(self):
        sample = item("Hidden", id="unwanted", createdAt=CREATED)
        self.write(item("No ID", createdAt=CREATED) + item("No date", id="missing")
                   + item("Old", checked=True, id="old", completedAt=PAST)
                   + item("Missing completion", checked=True, id="no-time", createdAt=PAST)
                   + "<!-- ordinary\n" + sample + "-->\n"
                   + "~~~markdown\n" + sample + "~~~\n"
                   + "  > " + sample.replace("\n", "\n  > ") + "\n"
                   + item("Keep &amp; read", id="keep", createdAt=CREATED))
        self.assertEqual([row["title"] for row in self.rows()], ["Keep & read"])

    def test_visible_regular_files_at_grant_root_only(self):
        self.write(item("Mine", id="mine", createdAt=CREATED))
        content = HEADER + item("Hidden", id="foreign", createdAt=CREATED)
        outside = self.base / "Else.todo"
        outside.write_text(content)
        (self.folder / ".hidden.todo").write_text(content)
        (self.folder / "unrelated.txt").write_text(content)
        (self.folder / "nested").mkdir()
        (self.folder / "nested/other.todo").write_text(content)
        (self.folder / "linked.todo").symlink_to(outside)
        os.link(outside, self.folder / "hardlink.todo")
        self.assertEqual([row["title"] for row in self.rows()], ["Mine"])
        alias = self.base / "alias"
        alias.symlink_to(self.folder, target_is_directory=True)
        with self.assertRaises(OSError):
            reader.snapshot(alias)

    def test_reject_wrong_format_dates_duplicates_and_unstable_sources(self):
        for invalid in ("- [ ] A\n", meta("todo", version=2),
                        HEADER + item("A", id="a", createdAt=CREATED, due="2026-02-29"),
                        HEADER + item("A", id="a", createdAt="2026-01-01T12:00:00"),
                        HEADER + item("A", id="a", createdAt=CREATED) + item("B", id="a", createdAt=CREATED),
                        HEADER + '- [ ] Bad\n  <!-- todo-item: {"id":"a","id":"b"} -->\n'):
            self.path.write_text(invalid)
            with self.assertRaises(ValueError):
                self.rows()
        self.write(item("A", id="a", createdAt=CREATED))
        read = reader.document

        def concurrent_edit(*args):
            lines = read(*args)
            self.path.write_text(HEADER)
            return lines

        with patch.object(reader, "document", concurrent_edit), self.assertRaises(ValueError):
            self.rows()

    def test_bounded_batch_and_replay(self):
        self.write(item("A", id="a", createdAt=CREATED))
        first = self.rows()
        os.utime(self.path)
        self.assertEqual(self.rows(), first)
        with patch.object(reader, "MAX_FILE", 10), self.assertRaises(ValueError):
            self.rows()
        with patch.object(reader, "MAX_TASKS", 0), self.assertRaises(ValueError):
            self.rows()


if __name__ == "__main__":
    unittest.main()
