"""Check empty and changing file snapshots using the installed Workspace workers."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cases_google import cases
from test_worker_contract import stage


class WorkspaceFiles(unittest.TestCase):
    def install(self, slug):
        folder = Path(self.enterContext(TemporaryDirectory())).resolve()
        case = cases()[slug]
        stage(folder, slug, case)
        config = folder / "wire.json"
        job = dict(case["job"], id=slug, output=str(folder))
        feed = folder / (slug + ".posfeed")

        def poll(payload=None, *, changed=False):
            calls = []
            for command, response in case["cli"]:
                if payload is not None and not command.startswith("drive "):
                    response = payload
                if changed and command == "drive files get" and any(c[1] == command for c in calls):
                    response = dict(response, version="3")
                calls.append(("", command, response))
            config.write_text(json.dumps(dict(requests=calls, deny=False, repositories=[])))
            result = subprocess.run(
                [sys.executable, "-IB", HERE / "worker_transport.py", folder / "collect.py", config],
                cwd=folder, input=json.dumps(job).encode(), capture_output=True, timeout=10,
                env={"HOME": str(folder), "PATH": ""},
            )
            self.assertEqual(result.returncode, 1 if changed else 0, result.stderr)

        return feed, poll

    def test_empty_first_read_and_empty_refresh_keep_previous_content(self):
        sheet = dict(range="Sheet1!A1:B2", majorDimension="ROWS")
        for slug, empty in [
            ("googledocs", dict(documentId="doc", body=dict(content=[dict(table={})]))),
            ("googleslides", dict(presentationId="doc", slides=[dict(pageElements=[dict(image={})])])),
            ("googlesheets", sheet),
            ("googlesheets", dict(sheet, values=[[], ["", " \t"]])),
            ("googlesheets", dict(sheet, values=[[None, "\u200b"]])),
        ]:
            with self.subTest(slug=slug, empty=empty):
                feed, poll = self.install(slug)
                poll(empty)
                self.assertFalse(feed.exists())
                poll()
                previous = feed.read_bytes()
                poll(empty)
                self.assertEqual(feed.read_bytes(), previous)
                poll(empty, changed=True)
                self.assertEqual(feed.read_bytes(), previous)
                poll()
                self.assertEqual(feed.read_bytes(), previous)

    def test_sparse_sheet_keeps_positions_and_replaces_the_same_record(self):
        feed, poll = self.install("googlesheets")
        poll()
        previous, = json.loads(feed.read_bytes())
        poll(dict(range="Sheet1!A1:B2", majorDimension="ROWS", values=[[], [0, False]]))
        row, = json.loads(feed.read_bytes())
        self.assertEqual(row["text"], "Sheet1!A1:B2\n\n0\tFalse")
        for key in ("id", "account", "source"):
            self.assertEqual(row[key], previous[key])


if __name__ == "__main__":
    unittest.main()
