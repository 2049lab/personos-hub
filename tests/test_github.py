"""Exercise GitHub's two personal scopes together using the real offline ZIP transport."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_worker_contract import stage

TOKEN = "github-test-credential"
OWNER = {"id": 213}
OTHER = {"id": 913}
NOW = "2026-08-11T02:00:00Z"


def issue(number, **changes):
    return dict(id=number, title=f"Garden {number}", state="open", updated_at=NOW,
                user=OWNER, assignees=[OWNER], body="Plant index",
                html_url=f"https://github.com/demo/garden/issues/{number}?private=hidden") | changes


class GitHubCollectorTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.feed = self.folder / "github.posfeed"
        stage(self.folder, "github", {})

    def run_grant(self, assigned, created, *, fail=False, owner=OWNER):
        requests = [("api.github.com", "GET /user", owner)]
        for scope, data in (("assigned", assigned), ("created", created)):
            if data is not None:
                path = f"GET /issues?filter={scope}&state=all&sort=updated&direction=desc&per_page=100&page=1"
                requests.append(("api.github.com", path, data))
        config = self.folder / "responses.json"
        config.write_text(json.dumps(dict(requests=requests, deny=False, repositories=[])))
        payload = dict(id="github", token=TOKEN, output=str(self.folder))
        result = subprocess.run([sys.executable, "-IB", HERE / "worker_transport.py",
                                 self.folder / "collect.py", config], cwd=self.folder, capture_output=True,
                                input=json.dumps(payload).encode(), timeout=8, env={"HOME": str(self.folder), "PATH": ""})
        self.assertEqual(result.returncode, int(fail), result.stderr)
        self.assertEqual(result.stdout, b"")
        self.assertNotIn(TOKEN.encode(), result.stderr)
        if not fail and self.feed.exists():
            data = self.feed.read_bytes()
            self.assertNotIn(TOKEN.encode(), data)
            self.assertNotIn(b"hidden", data)
            return json.loads(data)

    def test_both_roles_authored_unassigned_pr_and_latest_duplicate(self):
        assigned = [issue(8, user=OTHER), issue(7, title="Obsolete")]
        created = [
            issue(7, title="Updated", updated_at="2026-08-11T06:00:00+02:00"),
            issue(6, assignees=[], pull_request={}, state="closed", updated_at="2026-08-11T03:00:00Z",
                  html_url="https://github.com/demo/garden/pull/6"),
            issue(5, assignees=[OTHER]),
        ]
        rows = self.run_grant(assigned, created)
        self.assertEqual([v["id"] for v in rows], ["7", "6", "8", "5"])
        self.assertEqual(rows[0]["title"], "Updated")
        self.assertIn("PR · closed", rows[1]["text"])
        self.assertIn("Created by me", rows[1]["text"])
        self.assertNotIn("Assigned to me", rows[1]["text"])
        self.assertIn("Assigned to me", rows[2]["text"])
        self.assertNotIn("Created by me", rows[2]["text"])
        self.assertTrue(all(v["source"] == "github" and
                            v["account"] == sha256(b"github/213").hexdigest() for v in rows))
        self.assertEqual(rows, self.run_grant(assigned[::-1], created[::-1]))
        # A stale second response must never replace a more recent first response.
        newer = created[0] | dict(state="closed")
        updated, = self.run_grant([newer], [assigned[1]])
        self.assertEqual(updated["id"], rows[0]["id"])
        self.assertEqual(updated["title"], "Updated")
        self.assertIn("Issue · closed", updated["text"])

    def test_newest_hundred_after_union(self):
        assigned = [issue(n, user=OTHER) for n in range(1, 101)]
        created = [issue(n, assignees=[]) for n in range(101, 201)]
        assigned[0]["updated_at"] = "2026-08-11T02:00:01Z"
        rows = self.run_grant(assigned, created)
        self.assertEqual(len(rows), 100)
        self.assertEqual(rows[0]["id"], "1")
        self.assertEqual(rows[-1]["id"], "102")

    def test_fail_closed_for_incomplete_or_foreign_data(self):
        self.run_grant([], [issue(1, assignees=[])])
        original = self.feed.read_bytes()
        for first, second in [
            ({"error": "denied"}, None),
            ([issue(2, assignees=[OTHER])], None),
            ([issue(2)], {"error": "rate limited"}),
            ([issue(2)], [issue(2, user=OTHER)]),
            ([issue(2)], [issue(3, user=None)]),
            ([issue(2)], [issue(3, body=TOKEN)]),
            ([issue(2)], [issue(3, html_url="https://example.invalid/x")]),
            ([], [issue(n) for n in range(1, 102)]),
        ]:
            self.run_grant(first, second, fail=True)
            self.assertEqual(self.feed.read_bytes(), original)
        self.run_grant([], [issue(2, user=OTHER, assignees=[])], owner=OTHER, fail=True)
        self.run_grant([], [])
        self.assertEqual(self.feed.read_bytes(), original)
