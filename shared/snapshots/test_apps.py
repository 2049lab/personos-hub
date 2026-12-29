"""Read-only API adapter tests. No accounts, real credentials or network traffic."""
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import apps
import publish

WHEN = "2026-04-02T17:00:01.123+08:00"
TOKEN = "synthetic-credential"
KEY = "synthetic-key"
OWNER = 126
OWNER_ROW = dict(id=OWNER, email="hidden", token="hidden")


def issue(number=1, **changes):
    row = dict(id=number, assignees=[OWNER_ROW], title="Read\nproposal", updated_at=WHEN,
               state="open", body="Review draft", html_url=f"https://github.com/demo/project/issues/{number}?secret=hidden")
    return row | changes


class CollectTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, {}, clear=True))
        self.enterContext(patch.object(apps.time, "sleep"))
        self.responses = []
        self.calls = []
        connect = self.enterContext(patch.object(apps, "HTTPSConnection"))
        connect.side_effect = self.connect

    def connect(self, host, timeout):
        test = self
        self.assertGreater(timeout, 0)

        class Connection:
            def request(self, method, target, body=None, headers=None):
                parsed = urlsplit(target)
                test.assertFalse(parsed.scheme or parsed.netloc)
                test.assertNotIn(TOKEN, target)
                test.assertNotIn(KEY, target)
                test.calls.append((host, method, parsed.path, parse_qs(parsed.query), headers,
                                   json.loads(body) if body else None))

            def close(self):
                pass

            def getresponse(self):
                reply = test.responses.pop(0)
                if isinstance(reply, Exception):
                    raise reply
                self.status = reply if isinstance(reply, int) else 200
                self.length = 0
                self.body = reply if isinstance(reply, bytes) else json.dumps(reply).encode()
                return self

            def read(self, maximum):
                return self.body[:maximum]

            def __enter__(self):
                return self

            def __exit__(self, *args):
                pass

        return Connection()

    def run_source(self, service, *responses, **kwargs):
        os.environ["PERSONOS_" + service.upper() + "_TOKEN"] = TOKEN
        self.responses = list(responses)
        count = apps.export(service, self.folder, **kwargs)
        self.assertEqual(self.responses, [])
        if not count:
            return []
        path = self.folder / (service + ".posfeed")
        rows, (source, owner) = publish.batch(path.read_bytes())
        self.assertEqual(len(rows), count)
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(service, source)
        self.assertRegex(owner, r"^[0-9a-f]{64}$")
        for value in ["hidden", TOKEN, KEY]:
            self.assertNotIn(value, path.read_text())
        return rows

    def test_github_scope_timestamp_and_repeat(self):
        first = self.run_source("github", OWNER_ROW, [issue(pull_request={})])[0]
        host, method, path, params, headers, _ = self.calls[1]
        self.assertEqual((host, method, path), ("api.github.com", "GET", "/issues"))
        self.assertEqual(params["filter"], ["assigned"])
        self.assertEqual(params["sort"], ["updated"])
        self.assertEqual(headers["Authorization"], "Bearer " + TOKEN)
        self.assertEqual(first["timestamp"], "2026-04-02T09:00:01+00:00")
        self.assertEqual(first["title"], "Read proposal")
        self.assertIn("PR · open", first["text"])
        self.assertIn("Review draft", first["text"])
        second = self.run_source("github", OWNER_ROW, [issue(body="Changed")])[0]
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(first["account"], second["account"])
        self.assertIn("Changed", second["text"])

    def test_gitlab_page_size_is_stable(self):
        def ticket(i):
            return issue(i, web_url=f"https://gitlab.com/demo/project/-/issues/{i}", description="Work")
        rows = self.run_source("gitlab", OWNER_ROW, [ticket(n) for n in range(1, 101)],
                               [ticket(101), ticket(102)], limit=101)
        self.assertEqual(len(rows), 101)
        host, _, path, params, headers, _ = self.calls[2]
        self.assertEqual((host, path), ("gitlab.com", "/api/v4/issues"))
        self.assertEqual(headers["PRIVATE-TOKEN"], TOKEN)
        self.assertEqual(params["page"], ["2"])
        self.assertEqual(params["scope"], ["assigned_to_me"])
        self.assertEqual(params["per_page"], ["100"])
        self.assertIn("Work", rows[-1]["text"])

    def test_linear_pages_account_change_and_partial_result(self):
        def page(n, owner=OWNER, cursor=None):
            row = dict(id=str(n), identifier=f"DEMO-{n}", title="Proposal", state={"name": "Review"},
                       updatedAt=WHEN, url="https://linear.app/demo/issue/DEMO-1")
            info = dict(hasNextPage=cursor is not None, endCursor=cursor)
            return {"data": {"viewer": {"id": owner, "assignedIssues": {"nodes": [row], "pageInfo": info}}}}
        rows = self.run_source("linear", page(1, cursor="next"), page(2))
        self.assertEqual(len(rows), 2)
        self.assertEqual(self.calls[1][-1]["variables"]["after"], "next")
        self.assertEqual(self.calls[0][-2]["Authorization"], TOKEN)
        self.assertIn("assignedIssues", self.calls[0][-1]["query"])
        self.assertNotIn("mutation", self.calls[0][-1]["query"])
        original = (self.folder / "linear.posfeed").read_bytes()
        for extra in [page(2, owner=234), page(2, cursor="next"), page(2) | {"errors": ["hidden"]}]:
            with self.assertRaises(apps.ExportError):
                self.run_source("linear", page(1, cursor="next"), extra)
            self.assertEqual(original, (self.folder / "linear.posfeed").read_bytes())

    def test_todoist_excludes_unrelated_tasks(self):
        value = dict(id="a", content="Draft", description="First pass", checked=False, is_deleted=False,
                     added_at=WHEN, responsible_uid=None, added_by_uid=str(OWNER))
        other = value | {"id": "b", "responsible_uid": "123", "content": "hidden"}
        mine = value | {"id": "c", "responsible_uid": OWNER, "added_by_uid": 123, "due": {"date": "2026-05-02"}}
        rows = self.run_source("todoist", OWNER_ROW, dict(results=[value, other], next_cursor="cursor"),
                               dict(results=[mine], next_cursor=None))
        self.assertEqual([v["id"] for v in rows], ["a", "c"])
        self.assertIn("2026-05-02", rows[1]["text"])
        self.assertEqual(self.calls[2][3]["cursor"], ["cursor"])

    def test_trello_key_token_in_header_only(self):
        value = dict(id="card", name="Move me", idMembers=[str(OWNER)], closed=False, dateLastActivity=WHEN,
                     shortUrl="https://trello.com/c/example", desc="Draft")
        with self.assertRaises(apps.ExportError):
            self.run_source("trello")
        self.assertFalse(self.calls)
        os.environ["PERSONOS_TRELLO_KEY"] = KEY
        rows = self.run_source("trello", OWNER_ROW, [value, value | {"id": "old", "dateLastActivity": "2024-01-01T00:00:00Z"}],
                               limit=1)
        self.assertEqual(rows[0]["id"], "card")
        self.assertEqual(self.calls[1][2], "/1/members/me/cards")
        self.assertEqual(self.calls[1][-2]["Authorization"], f'OAuth oauth_consumer_key="{KEY}", oauth_token="{TOKEN}"')
        with self.assertRaises(apps.ExportError):
            self.run_source("trello", OWNER_ROW, [value | {"idMembers": ["another"]}])

    def test_notion_only_visible_text_of_selected_types(self):
        key = "a" * 32
        page = dict(id=key, object="page", last_edited_time=WHEN,
                    properties={"Name": {"type": "title", "title": [{"plain_text": "Report"}]},
                                "Email": {"type": "email", "email": "hidden"}})
        data = dict(results=[page, page | {"in_trash": True}], next_cursor=None, has_more=False)
        blocks = dict(results=[
            {"type": "paragraph", "paragraph": {"rich_text": [{"plain_text": "Done", "href": "hidden"}]}},
            {"type": "image", "image": {"url": "hidden"}},
            {"type": "child_page", "child_page": {"title": "hidden"}},
        ])
        row = self.run_source("notion", OWNER_ROW, data, blocks)[0]
        self.assertEqual(row["title"], "Report")
        self.assertIn("Done", row["text"])
        self.assertEqual(self.calls[1][-1]["page_size"], 10)
        self.assertEqual(self.calls[2][2], f"/v1/blocks/{key}/children")
        self.assertEqual(self.calls[2][3], {"page_size": ["24"]})

    def test_asana_workspaces_and_paging(self):
        value = dict(gid="111", name="Task", completed=False, assignee={"gid": str(OWNER)}, modified_at=WHEN,
                     permalink_url="https://app.asana.com/0/555/111", notes="Review")
        user = {"data": {"gid": str(OWNER)}}
        workspaces = {"data": [{"gid": "555"}, {"gid": "888"}], "next_page": None}
        last = {"data": [], "next_page": None}
        first = {"data": [value], "next_page": {"offset": "next", "uri": "https://example.invalid"}}
        rows = self.run_source("asana", user, workspaces, first, last, last)
        self.assertEqual(rows[0]["id"], "111")
        self.assertEqual(self.calls[2][3]["workspace"], ["555"])
        self.assertEqual(self.calls[3][3]["offset"], ["next"])
        self.assertEqual(self.calls[4][3]["workspace"], ["888"])
        self.assertTrue(all(v[0] == "app.asana.com" for v in self.calls))
        self.run_source("asana", user, last, workspace="777")
        self.assertEqual(self.calls[-1][3]["workspace"], ["777"])

    def test_clickup_team_filter_time_and_scope(self):
        row = dict(id="item", name="Review", date_updated="1704067200123", assignees=[OWNER_ROW],
                   status={"status": "Open"}, url="https://app.clickup.com/t/item")
        data = {"tasks": [row], "last_page": True}
        user = {"user": OWNER_ROW}
        rows = self.run_source("clickup", user, {"teams": [{"id": "555"}]}, data)
        self.assertEqual(rows[0]["timestamp"], "2024-01-01T00:00:00+00:00")
        self.assertEqual(self.calls[2][2], "/api/v2/team/555/task")
        self.assertEqual(self.calls[2][3]["assignees[]"], [str(OWNER)])
        self.assertEqual(self.calls[2][-2]["Authorization"], TOKEN)
        self.run_source("clickup", user, data, workspace="777")
        self.assertEqual(self.calls[-1][2], "/api/v2/team/777/task")

    def test_failed_exports_keep_last_snapshot(self):
        self.run_source("github", OWNER_ROW, [issue()])
        path = self.folder / "github.posfeed"
        before = path.read_bytes()
        for invalid in [401, 403, 429, 302, 503, b"{", TimeoutError(), [issue(assignees=[])],
                        [issue(body=TOKEN)], [issue(), issue()], [issue(updated_at="2025-01-01T00:00:00")],
                        [issue(html_url="https://other.invalid/page")]]:
            with self.assertRaises((apps.ExportError, ValueError, OSError)):
                self.run_source("github", OWNER_ROW, invalid)
            self.assertEqual(before, path.read_bytes())
        with self.assertRaises(publish.FeedError):
            self.run_source("github", {"id": 2}, [issue(assignees=[{"id": 2}])])
        self.assertEqual(self.run_source("github", OWNER_ROW, []), [])
        self.assertEqual(before, path.read_bytes())

    def test_permissions_lock_and_fresh_directory(self):
        with self.assertRaises(apps.ExportError):
            apps.export("github", self.folder)
        with self.assertRaises(apps.ExportError):
            self.run_source("github", workspace="1")
        with (self.folder / ".github.running").open("wb") as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            with self.assertRaises(BlockingIOError):
                self.run_source("github")
        self.assertFalse(self.calls)
        self.assertFalse(list(self.folder.glob("*.posfeed")))

    def test_isolated_flat_install_missing_or_invalid_credentials(self):
        for name in ("apps.py", "publish.py"):
            shutil.copyfile(HERE / name, self.folder / name)
        for env in ({}, {"PERSONOS_GITHUB_TOKEN": TOKEN + "\r\n"}):
            process = subprocess.run([sys.executable, "-IB", self.folder / "apps.py", "github", self.folder],
                                     env=env, cwd="/", capture_output=True, timeout=10)
            self.assertNotEqual(process.returncode, 0)
            self.assertIn(b"PERSONOS_GITHUB_TOKEN", process.stderr)
            self.assertNotIn(TOKEN.encode(), process.stderr + process.stdout)
            self.assertNotIn(b"Traceback", process.stderr)
        self.assertFalse(list(self.folder.glob("*.posfeed")))


if __name__ == "__main__":
    unittest.main()
