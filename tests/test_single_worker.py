"""A targeted contract run still builds and exercises the installed ZIP."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("test_worker_contract.py").resolve()


class SingleWorkerTests(unittest.TestCase):
    def run_worker(self, slug):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        feeds = folder / "fixture output"
        result = subprocess.run([sys.executable, "-IB", SCRIPT, "--only", slug, "--feeds", feeds],
                                cwd=folder, capture_output=True, text=True, timeout=45)
        return result, feeds

    def test_one_zip_and_one_set_of_feeds(self):
        result, feeds = self.run_worker("gmail")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PASS gmail", result.stdout)
        self.assertEqual([folder.name for folder in feeds.iterdir()], ["gmail"])
        feed, = (feeds / "gmail").glob("*.posfeed")
        row, = json.loads(feed.read_bytes())
        self.assertEqual(row["source"], "gmail")

    def test_invalid_selections_do_not_start_a_run(self):
        for slug, explanation in (("missing-collector-12345", "Unknown collector"),
                                  ("browser", "not a snapshot"), ("mail-exports", "not a snapshot")):
            with self.subTest(slug=slug):
                result, feeds = self.run_worker(slug)
                self.assertEqual(result.returncode, 2)
                self.assertIn(explanation, result.stderr)
                self.assertIn(slug, result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertFalse(feeds.exists())


if __name__ == "__main__":
    unittest.main()
