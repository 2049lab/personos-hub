"""Mail progress is an uncommitted proposal until the host acknowledges the batch."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared/mail"))
import mail_cursor as cursor


class CursorTest(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.state = self.folder / ".mail-state.json"
        self.next = self.folder / ".mail-next.json"
        self.enterContext(patch.dict(os.environ, PERSONOS_MAIL_CURSOR="1"))

    def test_proposal_requires_acknowledgement(self):
        progress = {"page": "a"}
        cursor.save(self.folder, "owner", progress, more=True)
        self.assertIsNone(cursor.load(self.folder, "owner"))
        self.next.rename(self.state)
        cursor.save(self.folder, "owner", {"page": "b"})
        self.assertEqual(cursor.load(self.folder, "owner"), progress)
        with self.assertRaises(ValueError):
            cursor.load(self.folder, "other")
        with self.assertRaises(FileExistsError):
            cursor.save(self.folder, "owner", {})

    def test_bad_files_and_legacy_mode(self):
        with self.assertRaises(ValueError):
            cursor.save(self.folder, "owner", {"page": "a" * cursor.MAX_BYTES})
        self.state.symlink_to(self.next)
        with self.assertRaises(ValueError):
            cursor.load(self.folder, "owner")
        del os.environ["PERSONOS_MAIL_CURSOR"]
        self.assertIsNone(cursor.load(self.folder, "owner"))
        cursor.save(self.folder, "owner", {})
        self.assertFalse(self.next.exists())
