"""Exercise Logseq's file graph boundary using private temporary fixtures only."""
from __future__ import annotations

from datetime import datetime, timezone
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
original = sys.path[:]
try:
    sys.path[:0] = [str(ROOT / "shared/snapshots"), str(ROOT / "tests")]
    from cases_logseq import cases
    import publish
    spec = importlib.util.spec_from_file_location("logseq_scope", ROOT / "connectors/logseq/directory_scope.py")
    scope = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scope)
finally:
    sys.path[:] = original


class LogseqTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.graph = self.root / "Library"
        (self.graph / "logseq").mkdir(parents=True)
        self.pages = self.graph / "pages"
        self.pages.mkdir()

    def write(self, path, value):
        target = self.graph / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(value if isinstance(value, bytes) else value.encode())
        return target

    def rows(self):
        data = scope.snapshot(self.graph)
        if not data:
            return []
        self.assertNotIn(str(self.graph).encode(), data)
        return publish.batch(data)[0]

    def test_replay_dates_and_changes(self):
        for name, contents in cases()["logseq"]["directory"].items():
            self.write(name, contents)
        os.utime(self.pages / "Orchard.org", (1704067200, 1704067200))
        rows = self.rows()
        self.assertEqual(rows, self.rows())
        self.assertEqual(len(rows), 2)
        journal, page = rows
        self.assertEqual(journal["timestamp"], datetime(2026, 5, 3).astimezone().isoformat())
        self.assertEqual(page["timestamp"], datetime(2024, 1, 1, tzinfo=timezone.utc).isoformat())
        self.assertIn("TODO 1 · DONE 1", journal["text"])
        self.assertIn("NOW 1 · WAIT 1", page["text"])
        self.assertNotIn("Excluded", str(rows))
        self.write("journals/2026_05_03.md", "- DONE Check seedlings")
        changed = self.rows()[0]
        self.assertEqual(journal["id"], changed["id"])
        self.assertEqual(journal["account"], changed["account"])
        self.assertNotEqual(journal["text"], changed["text"])

    def test_privacy_markers_skip_entire_file(self):
        for i, marker in enumerate((
            "private:: true", "  PUBLIC:: false", ":PRIVATE: t", "#+PUBLIC: no", "tags:: private",
            "#+FILETAGS: :private:", "- [[Supper]] #private", "** Diary :noexport:", "publish: false",
            "-----BEGIN PGP MESSAGE-----", "  - #[[private]]", "  - #私密", "visibility:: private",
        )):
            self.write(f"pages/note{i}.md", f"- Public part\n{marker}\n- Sensitive")
        self.write("pages/private___Travel.org", "* Hidden")
        self.assertEqual(self.rows(), [])

    def test_scope_is_direct_notes_only(self):
        for path in ("README.md", "logseq/config.md", "logseq/bak/old.org", "assets/other.md",
                     "pages/.hidden.md", "pages/backups/copy.md", "pages/paper.pdf",
                     "pages/nested.org/other.md", "journals/.trash/deleted.md"):
            self.write(path, "Outside scope")
        self.write("pages/Garden___Beds.md", "- [[Plants]] · 花园")
        row, = self.rows()
        self.assertEqual(row["title"], "Page · Garden/Beds")
        self.assertIn("[[Plants]]", row["text"])

    def test_invalid_or_binary_files(self):
        for i, value in enumerate((b"", b"  \n ", b"\xff\x80", b"abc\x00", b"hello\x01\x03",
                                   b"%PDF-1.4\n1 0 obj", b"z" * (scope.MAX_FILE_BYTES + 1))):
            self.write(f"pages/bad{i}.org", value)
        self.assertEqual(self.rows(), [])

    def test_fences_and_task_keywords(self):
        body = (
            "- DOING Sow seeds\n  - [ ] Prepare\n  - [X] Water\n## LATER Review\n"
            "```md\n- TODO Example\n```\n#+BEGIN_SRC org\n* DONE Example\n#+END_SRC\n"
            "* IN-PROGRESS Build\n* WAITING Rain\n* CANCELLED Drain\n- DONEISH Example"
        )
        self.assertEqual(scope.tasks(body),
                         "DOING 1 · TODO 1 · DONE 1 · LATER 1 · IN-PROGRESS 1 · WAITING 1 · CANCELLED 1")

    def test_custom_dates_fall_back_to_change_time(self):
        for i, name in enumerate(("2026-05-01", "20260501", "2026_02_30", "Custom")):
            path = self.write(f"journals/{name}.org", "* Journal")
            os.utime(path, (1704067200 + i, 1704067200 + i))
        rows = self.rows()
        self.assertEqual([r["title"] for r in rows][-2:], ["Journal · 2026-05-01"] * 2)
        self.assertEqual(len(set(r["id"] for r in rows)), 4)
        self.assertEqual(rows[1]["timestamp"], "2024-01-01T00:00:02+00:00")

    def test_symlinks_hard_links_and_fifo_never_read(self):
        outside = self.root / "outside"
        outside.write_text("Outside note")
        (self.pages / "linked.org").symlink_to(outside)
        os.link(outside, self.pages / "hard.md")
        os.mkfifo(self.pages / "pipe.md")
        self.assertEqual(self.rows(), [])
        (self.graph / "journals").symlink_to(self.pages, target_is_directory=True)
        with self.assertRaises((ValueError, OSError)):
            self.rows()

    def test_requires_real_granted_graph_marker(self):
        (self.graph / "logseq").rmdir()
        with self.assertRaises((ValueError, OSError)):
            self.rows()
        (self.graph / "logseq").symlink_to(self.root, target_is_directory=True)
        with self.assertRaises((ValueError, OSError)):
            self.rows()
        (self.graph / "logseq").unlink()
        (self.graph / "logseq").mkdir()
        alias = self.root / "alias"
        alias.symlink_to(self.graph, target_is_directory=True)
        for path in (alias, self.graph / ".." / "Library", Path("graph")):
            with self.assertRaises((ValueError, OSError)):
                scope.snapshot(path)

    def test_graph_identity_and_file_replacement(self):
        path = self.write("pages/Note.md", "- Today")
        before, = self.rows()
        self.graph.rename(self.root / "old")
        self.write("logseq/config.edn", "{}")
        self.write("pages/Note.md", "- Today")
        after, = self.rows()
        self.assertNotEqual(before["account"], after["account"])
        original = scope.read_page

        def replace(*args):
            path.rename(self.pages / "old.txt")
            path.write_text("- Replacement")
            return original(*args)

        with patch.object(scope, "read_page", side_effect=replace), self.assertRaises(ValueError):
            self.rows()

    def test_limits_keep_newest_whole_records(self):
        for i in range(4):
            path = self.write(f"pages/Test{i}.md", f"Plan {i}")
            os.utime(path, (1704067200 + i, 1704067200 + i))
        with patch.object(scope, "MAX_FILES", 2):
            self.assertEqual([r["text"] for r in self.rows()], ["Plan 3", "Plan 2"])
        with patch.object(scope, "MAX_BYTES", 380):
            self.assertEqual([r["text"] for r in self.rows()], ["Plan 3"])
        with patch.object(scope, "MAX_ENTRIES", 2), self.assertRaises(ValueError):
            self.rows()


if __name__ == "__main__":
    unittest.main()
