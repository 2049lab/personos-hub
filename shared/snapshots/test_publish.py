"""Exercise the command and snapshot writer with synthetic local records."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish


SAMPLE = dict(source="garden", account="garden-1", id="entry-1", title="香草",
              text="Plant mint.", timestamp="2026-04-02T09:00:00Z")


def encode(value):
    return json.dumps(value, ensure_ascii=False).encode()


class PublisherTest(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.output = self.folder / "garden.posfeed"

    def run_cli(self, data):
        return subprocess.run([sys.executable, "-IB", publish.__file__, self.output], input=data,
                              capture_output=True, timeout=10)

    def test_stdin_object_and_snapshot_replacement(self):
        result = self.run_cli(encode(SAMPLE))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(self.output.read_bytes()), [SAMPLE])
        self.assertEqual(self.output.stat().st_mode & 0o777, 0o600)
        rows = [dict(SAMPLE, text="Water the mint."), dict(SAMPLE, id="entry-2", timestamp="2026-04-02T10:30:00+08:00")]
        self.assertEqual(self.run_cli(encode(rows)).returncode, 0)
        self.assertEqual(json.loads(self.output.read_bytes()), rows)
        self.assertEqual(publish.publish(self.output, encode(rows[1])), 1)
        self.assertEqual(json.loads(self.output.read_bytes()), rows[1:])

    def test_account_and_source_have_distinct_windows(self):
        publish.publish(self.output, encode(SAMPLE))
        original = self.output.read_bytes()
        for other in (dict(SAMPLE, account="garden-2"), dict(SAMPLE, source="notes")):
            for value in (other, [SAMPLE, other]):
                with self.assertRaises(publish.FeedError):
                    publish.publish(self.output, encode(value))
            new_path = self.folder / f"{other['source']}-{other['account']}.posfeed"
            publish.publish(new_path, encode(other))
            self.assertEqual(json.loads(new_path.read_bytes()), [other])
        self.assertEqual(self.output.read_bytes(), original)

    def test_bad_second_record_preserves_last_snapshot(self):
        publish.publish(self.output, encode(SAMPLE))
        before = self.output.stat().st_ino
        for changes in ({"id": SAMPLE["id"]}, {"timestamp": "2026-02-31T09:00:00Z"},
                        {"timestamp": "2026-02-01T09:00:00"}, {"timestamp": "2026-02-01T09:00:00.001Z"},
                        {"title": "a\nb"}, {"text": "\0"}, {"text": "   "}, {"source": "INVALID"},
                        {"title": "字" * 171}, {"id": 4}, {"text": "a" * (512 * 1024)},
                        {"text": {}}, {"api_key": "private-placeholder"}):
            second = dict(SAMPLE, id="entry-2") | changes
            with self.subTest(fields=list(changes)), self.assertRaises(ValueError):
                publish.publish(self.output, encode([SAMPLE, second]))
        self.assertEqual(before, self.output.stat().st_ino)

    def test_rejects_empty_truncated_duplicate_and_oversized_inputs(self):
        for data in (b"", b"[]", b"{}", b"\xff", encode(SAMPLE)[:-1], encode(SAMPLE) * 2,
                     b'{"title":"duplicate",' + encode(SAMPLE)[1:],
                     encode([dict(SAMPLE, id="caf\u00e9"), dict(SAMPLE, id="cafe\u0301")]),
                     encode([SAMPLE] * 2001), b" " * (publish.MAX_BYTES + 1)):
            with self.assertRaises(ValueError):
                publish.publish(self.output, data)
        self.assertFalse(self.output.exists())
        failed = self.run_cli(encode(dict(SAMPLE, token="private-placeholder")))
        self.assertNotEqual(failed.returncode, 0)
        self.assertNotIn(b"private-placeholder", failed.stdout + failed.stderr)

    def test_rejects_links_and_wrong_extension(self):
        original = self.folder / "original"
        original.write_bytes(encode([SAMPLE]))
        self.output.symlink_to(original)
        hard = self.folder / "hard.posfeed"
        os.link(original, hard)
        link = self.folder / "linked"
        link.symlink_to(self.folder, target_is_directory=True)
        for path in (self.output, hard, link / "next.posfeed", original, self.folder / ".hidden.posfeed"):
            with self.assertRaises((ValueError, OSError)):
                publish.publish(path, encode(dict(SAMPLE, text="Changed")))
        self.assertEqual(json.loads(original.read_bytes()), [SAMPLE])
        self.assertFalse((self.folder / "next.posfeed").exists())

    def test_interrupted_rename_leaves_only_last_complete_snapshot(self):
        publish.publish(self.output, encode(SAMPLE))
        with patch.object(os, "replace", side_effect=OSError), self.assertRaises(OSError):
            publish.publish(self.output, encode(dict(SAMPLE, text="Changed")))
        self.assertEqual(list(self.folder.iterdir()), [self.output])
        self.assertEqual(json.loads(self.output.read_bytes()), [SAMPLE])


if __name__ == "__main__":
    unittest.main()
