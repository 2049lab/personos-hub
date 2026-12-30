"""Page through a synthetic team workspace using the actual Capsule installation ZIP."""
from hashlib import sha256
from http import client
import io
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_worker_contract import stage

USER = {"user": {"id": 81}}
NEXT = '<https://api.capsulecrm.com/api/v2/tasks?page=2>; rel="next"'
TOKEN = "sample-task-key"
UPDATED = "2026-11-01T01:20:30Z"


def task(n, user=81, **extra):
    return {"id": n, "description": f"Task {n}", "owner": {"id": user}, "status": "OPEN",
            "updatedAt": UPDATED, "dueOn": "2026-11-08", "party": {"name": "Private customer"},
            "detail": "Private note", **extra}


class Reply(io.BytesIO):
    def __init__(self, payload, link="", status=200):
        super().__init__(json.dumps(payload).encode())
        self.status = status
        self.link = link

    @property
    def length(self):
        return len(self.getbuffer()) - self.tell()

    def getheader(self, name, default=None):
        return self.link if name.lower() == "link" else default


class CapsuleTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        stage(self.folder, "capsulecrm", {})
        self.output = self.folder / "capsulecrm.posfeed"

    def collect(self, *pages):
        replies = iter([Reply(USER), *pages])
        self.targets = []

        class Connection:
            def __init__(conn, host, timeout):
                self.assertEqual(host, "api.capsulecrm.com")
                self.assertTrue(0 < timeout <= 10)

            def request(conn, method, url, headers, body=None):
                self.assertEqual(method, "GET")
                self.assertIsNone(body)
                self.assertEqual(headers["Authorization"], "Bearer " + TOKEN)
                self.assertNotIn(TOKEN, url)
                self.targets.append(url)

            def getresponse(conn):
                return next(replies)

            def close(conn):
                pass

        job = dict(id="capsulecrm", token=TOKEN, output=str(self.folder))
        with patch.object(client, "HTTPSConnection", Connection), patch.object(sys, "path", sys.path.copy()):
            worker = runpy.run_path(str(self.folder / "collect.py"))
            worker["collect"](job)
        self.assertIsNone(next(replies, None))
        self.assertEqual(self.targets[0], "/api/v2/users/current")
        for number, target in enumerate(self.targets[1:], 1):
            url = urlsplit(target)
            self.assertEqual(url.path, "/api/v2/tasks")
            self.assertEqual(parse_qs(url.query), {"status": ["open"], "page": [str(number)], "perPage": ["100"]})

    def test_owner_on_page_three_and_later_edit(self):
        first = [task(n, user=9) for n in range(1, 101)]
        second = [task(101, owner=None), task(102, status="COMPLETED"), task(103, user=12)]
        self.collect(Reply({"tasks": first}, NEXT),
                     Reply({"tasks": second}, NEXT.replace("page=2", "page=3")),
                     Reply({"tasks": [task(104)]}))
        row, = json.loads(self.output.read_bytes())
        self.assertEqual(row["account"], sha256(b"capsulecrm/81").hexdigest())
        self.assertEqual((row["source"], row["id"], row["title"], row["timestamp"]),
                         ("capsulecrm", "104", "Task 104", UPDATED))
        self.assertIn("2026-11-08", row["text"])
        self.assertNotIn("Private", str(row))
        self.collect(Reply({"tasks": [task(104, description="Review")]}))
        updated, = json.loads(self.output.read_bytes())
        self.assertEqual(updated["id"], row["id"])
        self.assertEqual(updated["title"], "Review")

    def test_full_pages_without_link_and_more_than_one_snapshot(self):
        pages = [Reply({"tasks": [task(k) for k in range(n, n + 100)]}) for n in range(1, 2001, 100)]
        self.collect(*pages, Reply({"tasks": [task(2001)]}))
        rows = json.loads(self.output.read_bytes())
        self.assertEqual(len(rows), 2000)
        extra, = json.loads((self.folder / "capsulecrm-2.posfeed").read_bytes())
        self.assertEqual(extra["id"], "2001")
        self.assertEqual(rows[0]["account"], extra["account"])

    def test_overlapping_pages_reuse_one_owner_record(self):
        self.collect(Reply({"tasks": [task(1), task(2, user=9)]}, NEXT),
                     Reply({"tasks": [task(1, description="Updated", updatedAt="2026-11-02T00:00:00Z"), task(3)]}))
        self.assertEqual({row["id"]: row["title"] for row in json.loads(self.output.read_bytes())},
                         {"1": "Updated", "3": "Task 3"})

    def test_no_partial_publication_after_a_late_error_or_repeated_page(self):
        for failure in (Reply({}, status=429), Reply({"tasks": [task(1)]}, NEXT), Reply({"tasks": None})):
            with self.subTest(failure=failure), self.assertRaises(ValueError):
                self.collect(Reply({"tasks": [task(1)]}, NEXT), failure)
            self.assertFalse(self.output.exists())

    def test_empty_and_unassigned(self):
        self.collect(Reply({"tasks": [task(1, user=11), task(2, owner=None), task(3, status="PENDING")]}))
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
