"""Run the installed team workers with synthetic responses, including failure and replay."""
from __future__ import annotations

import base64
from contextlib import closing
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent / "teamdocs")]
import publish
import teamdocs


TOKEN = "synthetic-credential"
EMAIL = "test@example.invalid"
SITE = "12345678-1234-1234-1234-123456789abc"
ATLAS = dict(account=EMAIL, token=TOKEN, resource=SITE)
JIRA = dict(id="jira", **ATLAS)
CONFLUENCE = dict(id="confluence", **ATLAS)
FIGMA = dict(id="figma", token=TOKEN, resource="syntheticFileKey")
AIRTABLE = dict(id="airtable", token=TOKEN, resource="app12345678901234", range="tbl12345678901234")
USER = dict(accountId="test:abc-123", emailAddress="hidden")
WHEN = "2024-04-05T23:59:59.431+0800"
ISSUE = dict(id="402", key="DEMO-42", fields=dict(summary="Plant basil", status={"name": "Open"},
                                                  assignee=USER, updated=WHEN, description="hidden"))
PAGE = dict(content=dict(type="page", status="current", id="33", title="Garden", history={"createdBy": USER},
                         body="hidden"), lastModified=WHEN, excerpt="Beds and tools", url="hidden")
PROFILE = dict(id="usr12345678901234", email="hidden")
COMMENT = dict(file_key=FIGMA["resource"], id="23", message="Move title", user=dict(handle="Aster", email="hidden"),
               created_at=WHEN, reactions=["hidden"])
RECORD = dict(id="rec12345678901234", createdTime=WHEN,
              fields=dict(Title="Garden", Score=0, Ready=False, Media=[{"url": "hidden"}], Assignee={"name": "hidden"}))


class TestTeamDocs(unittest.TestCase):
    def setUp(self):
        self.directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.calls = []
        self.responses = []
        self.enterContext(patch.object(teamdocs, "HTTPSConnection", side_effect=self.connect))

    def connect(self, host, timeout):
        self.assertGreater(timeout, 0)
        test = self

        class Connection:
            def request(self, method, target, headers):
                test.assertEqual(method, "GET")
                test.assertNotIn(TOKEN, target)
                test.assertNotIn(EMAIL, target)
                url = urlsplit(target)
                test.calls.append((host, url.path, parse_qs(url.query), headers))

            def getresponse(self):
                value = test.responses.pop(0)
                if isinstance(value, Exception):
                    raise value
                self.status = value if type(value) is int else 200
                self.length = 0
                self.body = json.dumps(value).encode()
                return closing(self)

            def read(self, limit):
                return self.body[:limit]

            def close(self):
                pass

        return Connection()

    def export(self, job, *responses):
        self.calls.clear()
        self.responses = list(responses)
        count = teamdocs.export(dict(job, output=str(self.directory)))
        self.assertFalse(self.responses)
        if not count:
            return []
        output = self.directory / (job["id"] + ".posfeed")
        data = output.read_bytes()
        for value in ("hidden", TOKEN, EMAIL):
            self.assertNotIn(value.encode(), data)
        self.assertEqual(output.stat().st_mode & 0o777, 0o600)
        records, (source, account) = publish.batch(data)
        self.assertEqual(source, job["id"])
        self.assertRegex(account, "^[0-9a-f]{64}$")
        self.assertEqual(count, len(records))
        return records

    def test_jira_only_current_assignee_and_stable_edits(self):
        other = dict(ISSUE, fields=dict(ISSUE["fields"], assignee={"accountId": "another"}))
        row, = self.export(JIRA, USER, dict(issues=[ISSUE, other]))
        self.assertEqual(row["timestamp"], "2024-04-05T15:59:59Z")
        self.assertIn("Plant basil", row["title"])
        self.assertEqual(self.calls[0][:2], ("api.atlassian.com", f"/ex/jira/{SITE}/rest/api/3/myself"))
        self.assertEqual(self.calls[1][1], f"/ex/jira/{SITE}/rest/api/3/search/jql")
        self.assertEqual(self.calls[1][2]["maxResults"], ["50"])
        self.assertIn("assignee = currentUser()", self.calls[1][2]["jql"][0])
        basic = base64.b64encode((EMAIL + ":" + TOKEN).encode()).decode()
        self.assertEqual(self.calls[1][-1]["Authorization"], "Basic " + basic)
        edited = dict(ISSUE, fields=dict(ISSUE["fields"], status={"name": "Closed"}))
        updated, = self.export(JIRA, USER, dict(issues=[edited]))
        self.assertEqual(updated["id"], row["id"])
        self.assertIn("Closed", updated["text"])

    def test_confluence_my_current_pages(self):
        others = [dict(PAGE, content=dict(PAGE["content"], **change)) for change in
                  (dict(type="blogpost"), dict(status="draft"), dict(history={"createdBy": {"accountId": "other"}}))]
        row, = self.export(CONFLUENCE, USER, dict(results=[PAGE, *others]))
        self.assertEqual(row["text"], "Garden\nBeds and tools")
        self.assertEqual(self.calls[0][:2], ("api.atlassian.com", f"/ex/confluence/{SITE}/wiki/rest/api/user/current"))
        self.assertEqual(self.calls[1][1], f"/ex/confluence/{SITE}/wiki/rest/api/search")
        self.assertIn("creator = currentUser()", self.calls[1][2]["cql"][0])
        self.assertEqual(self.calls[1][2]["limit"], ["25"])
        self.assertNotIn("body", self.calls[1][2]["expand"][0])

    def test_figma_selected_file_only_newest_comments(self):
        comments = [dict(COMMENT, id=str(i), created_at=f"2024-04-05T10:{i // 60:02d}:{i % 60:02d}Z")
                    for i in range(101)]
        rows = self.export(FIGMA, PROFILE, dict(comments=comments))
        self.assertEqual(len(rows), 100)
        self.assertEqual(rows[0]["id"], "syntheticFileKey/100")
        self.assertEqual(self.calls[1][:2], ("api.figma.com", "/v1/files/syntheticFileKey/comments"))
        self.assertEqual(self.calls[1][-1]["X-Figma-Token"], TOKEN)
        with self.assertRaises(ValueError):
            self.export(FIGMA, PROFILE, dict(comments=[COMMENT, dict(COMMENT, file_key="other")]))

    def test_airtable_bounded_pages_scalar_fields_only(self):
        page = {"records": [], "offset": "query/next"}
        rows = self.export(AIRTABLE, PROFILE, page, dict(records=[RECORD]))
        self.assertEqual(self.calls[0][:2], ("api.airtable.com", "/v0/meta/whoami"))
        self.assertEqual(self.calls[1][1], "/v0/app12345678901234/tbl12345678901234")
        self.assertIn("CREATED_TIME()", self.calls[1][2]["filterByFormula"][0])
        self.assertEqual(self.calls[2][2]["offset"], ["query/next"])
        self.assertEqual(self.calls[2][-1]["Authorization"], "Bearer " + TOKEN)
        self.assertEqual(rows[0]["text"], "Ready: False\nScore: 0\nTitle: Garden")
        for responses in ((page, page), tuple(dict(page, offset=str(i)) for i in range(4))):
            with self.assertRaises(ValueError):
                self.export(AIRTABLE, PROFILE, *responses)

    def test_invalid_grants_stop_before_any_request(self):
        for bad in (dict(JIRA, resource="../"), dict(CONFLUENCE, account="bad:email"),
                    dict(FIGMA, token="token\r\nheader"), dict(FIGMA, resource="a/../b"),
                    dict(AIRTABLE, resource="app"), dict(AIRTABLE, range="tbl?view=all")):
            with self.assertRaises(ValueError):
                self.export(bad)
            self.assertFalse(self.calls)

    def test_failure_or_empty_retains_snapshot(self):
        self.export(FIGMA, PROFILE, {"comments": [COMMENT]})
        output = self.directory / "figma.posfeed"
        saved = output.read_bytes()
        for failure in (302, 403, 429, TimeoutError(), {"err": "hidden"}, {"comments": [COMMENT, COMMENT]},
                        {"comments": [dict(COMMENT, message=TOKEN)]}, {"comments": [dict(COMMENT, created_at="invalid")]}):
            with self.assertRaises((TimeoutError, ValueError)):
                self.export(FIGMA, PROFILE, failure)
            self.assertEqual(len(self.calls), 2)
        with self.assertRaises(ValueError):
            self.export(FIGMA, dict(id="other"), dict(comments=[COMMENT]))
        self.assertFalse(self.export(FIGMA, PROFILE, dict(comments=[])))
        self.assertEqual(saved, output.read_bytes())

    def test_flat_jobs_with_no_project_imports(self):
        code = """
import json,runpy,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import teamdocs
responses = iter(json.loads(sys.argv[2]))
teamdocs.HTTPSConnection = lambda *a, **kw: sys.exit(98)
teamdocs.API.get = lambda *a, **kw: next(responses)
runpy.run_path(str(Path(sys.argv[1])/'collect.py'), run_name='__main__')
"""
        cases = [(JIRA, USER, dict(issues=[ISSUE])), (CONFLUENCE, USER, dict(results=[PAGE])),
                 (FIGMA, PROFILE, dict(comments=[COMMENT])), (AIRTABLE, PROFILE, dict(records=[RECORD]))]
        for job, identity, page in cases:
            folder = self.directory / job["id"]
            out = folder / "out"
            out.mkdir(parents=True)
            manifest = ROOT / "connectors" / job["id"] / "connector.json"
            for path, digest in json.loads(manifest.read_bytes())["runtime"]["files"].items():
                data = (ROOT / path).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), digest)
                (folder / Path(path).name).write_bytes(data)
            result = subprocess.run([sys.executable, "-IB", "-c", code, folder, json.dumps([identity, page])],
                                    cwd="/", env={}, input=json.dumps(dict(job, output=str(out))).encode(),
                                    capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(result.stdout + result.stderr)
            self.assertTrue((out / (job["id"] + ".posfeed")).is_file())


if __name__ == "__main__":
    unittest.main()
