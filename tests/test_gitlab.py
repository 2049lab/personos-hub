"""GitLab worker scope, credential boundaries and publication with synthetic responses."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "shared/snapshots")]
import apps
import cases_media
import publish
from test_worker_contract import exercise
from worker_transport import Reply

collect = runpy.run_path(str(ROOT / "connectors/gitlab/collect.py"))["collect"]
from gitlab_instance import GitLabClient

TOKEN = "pos-test-token-928531"
CUSTOM = "https://Forge.Example.invalid:8443/team/gitlab/"
AUTHORITY = "forge.example.invalid:8443"


class GitLabArchiveTests(unittest.TestCase):
    def test_default_and_self_managed_zip(self):
        example = cases_media.work_cases()["gitlab"]
        self.assertEqual(exercise("gitlab", example, None), 3)
        replies = []
        for _, route, value in example["replies"]:
            route = route.replace("/api/", "/team/gitlab/api/")
            route = route.replace("scope=reviews_for_me", "scope=all&reviewer_id=213")
            replies.append((AUTHORITY, route, value))
        custom = dict(example, job=dict(instance=CUSTOM), replies=replies)
        self.assertEqual(exercise("gitlab", custom, None), 3)


class GitLabTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.feed = self.folder / "gitlab.posfeed"
        self.job = dict(id="gitlab", output=str(self.folder), token=TOKEN)
        self.calls = []
        self.authority = "gitlab.com"
        self.enterContext(patch.object(os, "environ", {}))
        self.enterContext(patch.object(apps, "HTTPSConnection", self.connect))

    def connect(self, host, timeout):
        self.assertEqual(host, self.authority)
        self.assertTrue(0 < timeout <= 10)
        test = self

        class Connection:
            def request(self, method, target, headers):
                test.assertEqual(method, "GET")
                test.assertEqual(headers["PRIVATE-TOKEN"], test.job["token"])
                test.assertNotIn(test.job["token"], target)
                parsed = urlsplit(target)
                test.calls.append((parsed.path, parse_qs(parsed.query)))

            def getresponse(self):
                value = test.responses.pop(0)
                response = Reply(json.dumps(value).encode())
                response.status = value if type(value) is int else 200
                if 300 <= response.status < 400:
                    response.headers = {"Location": "https://other.example.invalid/api/v4/user"}
                return response

            def close(self):
                pass

        return Connection()

    def data(self):
        return [value for _, _, value in cases_media.work_cases()["gitlab"]["replies"]]

    def export(self, *responses):
        self.responses = list(responses)
        collect(self.job)
        self.assertFalse(self.responses)
        return publish.batch(self.feed.read_bytes())[0] if self.feed.exists() else []

    def test_three_scopes_stable_ids_and_minimal_metadata(self):
        owner, issues, authored, reviews = self.data()
        issues[0].update(description="excluded")
        authored[0].update(web_url="https://example.invalid/excluded", diff="excluded",
                           source_branch="excluded", description="excluded")
        reviews[0]["title"] += " https://example.invalid/private?signature=excluded"
        rows = self.export(owner, issues, authored, reviews)
        self.assertEqual(self.calls[0], ("/api/v4/user", {}))
        for actual, path, scope in zip(self.calls[1:], ["issues", "merge_requests", "merge_requests"],
                                       ["assigned_to_me", "created_by_me", "reviews_for_me"], strict=True):
            self.assertEqual(actual, ("/api/v4/" + path, dict(scope=[scope], state=["all"],
                order_by=["updated_at"], sort=["desc"], page=["1"], per_page=["100"])))
        self.assertEqual([r["id"] for r in rows], ["117", "mr:117", "mr:118"])
        self.assertEqual({r["account"] for r in rows}, {hashlib.sha256(b"gitlab/213").hexdigest()})
        self.assertEqual({r["source"] for r in rows}, {"gitlab"})
        self.assertIn("assigned · opened", rows[0]["text"])
        self.assertIn("author · merged", rows[1]["text"])
        self.assertIn("Merged at 2026-04-02T09:00:00+00:00", rows[1]["text"])
        self.assertIn("reviewer · opened", rows[2]["text"])
        self.assertEqual(self.feed.stat().st_mode & 0o777, 0o600)
        for value in ("https://", "excluded", TOKEN):
            self.assertNotIn(value, self.feed.read_text())

    def test_overlap_and_changed_state(self):
        owner, issues, authored, _ = self.data()
        authored[0]["reviewers"] = [owner]
        rows = self.export(owner, issues, authored, authored)
        self.assertEqual(len(rows), 2)
        self.assertIn("author and reviewer", rows[1]["text"])
        self.assertEqual(rows, self.export(owner, issues, authored, authored))
        issues[0].update(state="closed")
        self.assertIn("closed", self.export(owner, issues, [], [])[0]["text"])
        before = self.feed.read_bytes()
        with self.assertRaises(apps.ExportError):
            self.export(owner, [], authored, [dict(authored[0], title="Concurrent edit")])
        self.assertEqual(self.feed.read_bytes(), before)

    def test_default_variants_preserve_existing_account(self):
        rows = self.export(*self.data())
        for base in ("", "https://gitlab.com/", "HTTPS://GitLab.COM:443"):
            self.job.update(instance=base)
            self.assertEqual(rows, self.export(*self.data()))

    def test_self_managed_routes_roles_and_rotation(self):
        self.job.update(instance=CUSTOM)
        self.authority = AUTHORITY
        rows = self.export(*self.data())
        self.assertEqual([path for path, _ in self.calls], [
            "/team/gitlab/api/v4/" + route for route in ("user", "issues", "merge_requests", "merge_requests")
        ])
        self.assertEqual(self.calls[1][1]["scope"], ["assigned_to_me"])
        self.assertEqual(self.calls[2][1]["scope"], ["created_by_me"])
        self.assertEqual(self.calls[3][1]["scope"], ["all"])
        self.assertEqual(self.calls[3][1]["reviewer_id"], ["213"])
        self.assertNotIn(AUTHORITY, self.feed.read_text())
        self.assertEqual([row["id"] for row in rows], ["117", "mr:117", "mr:118"])
        self.job.update(instance=CUSTOM.lower().rstrip("/"), token="rotated-test-token")
        self.assertEqual(rows, self.export(*self.data()))
        before = self.feed.read_bytes()
        values = self.data()
        values[3][0]["reviewers"] = [dict(id=999)]
        with self.assertRaises(apps.ExportError):
            self.export(*values)
        self.assertEqual(self.feed.read_bytes(), before)

    def test_instance_and_owner_are_part_of_the_account(self):
        self.job.update(instance=CUSTOM)
        self.authority = AUTHORITY
        rows = self.export(*self.data())
        self.assertNotEqual(rows[0]["account"], hashlib.sha256(b"gitlab/213").hexdigest())
        before = self.feed.read_bytes()
        for base, host in (("https://gitlab.com", "gitlab.com"),
                           ("https://forge.example.invalid/team/gitlab", "forge.example.invalid"),
                           (CUSTOM.replace("team", "Team"), AUTHORITY),
                           ("https://192.0.2.22:8443/team/gitlab", "192.0.2.22:8443")):
            self.job.update(instance=base)
            self.authority = host
            with self.subTest(base=base), self.assertRaises(publish.FeedError):
                self.export(*self.data())
            self.assertEqual(self.feed.read_bytes(), before)

    def test_invalid_instances_rejected_before_any_request(self):
        for base in (
            " ", "http://git.example.invalid", "//git.example.invalid", "https://", "https://:8443",
            "https://user:pwd@host", "https://host@elsewhere", "https://host?key=123",
            "https://host#", "https://host//other", "https://host/../other", "https://host/a/./b",
            "https://host/%2e%2e", "https://host/%2Fother", "https://host\\other",
            "https://host/api/v4/", "https://host:0", "https://host:65536", "https://host:",
            "https://-bad.example", "https://bad..example", "https://host\n.example",
            "https://127.1", "https://0177.0.0.1", "https://0x7f000001", "https://ghоst.example",
        ):
            with self.subTest(base=base), self.assertRaises(ValueError):
                collect(self.job | dict(instance=base))
        self.assertEqual(self.calls, [])
        self.assertNotIn("PERSONOS_GITLAB_TOKEN", os.environ)
        self.assertFalse(self.feed.exists())

    def test_never_follows_redirects_or_arbitrary_routes(self):
        self.job.update(instance=CUSTOM)
        self.authority = AUTHORITY
        for code in (301, 302, 303, 307, 308):
            with self.subTest(code=code), self.assertRaises(apps.ExportError):
                self.export(code)
        self.assertEqual(self.calls, [("/team/gitlab/api/v4/user", {})] * 5)
        self.assertFalse(self.feed.exists())
        os.environ["PERSONOS_GITLAB_TOKEN"] = TOKEN
        client = GitLabClient(CUSTOM)
        for route in ("//other.example.invalid", "https://other.example.invalid", "/api/v4/projects"):
            with self.assertRaises(ValueError):
                client(route)
        with self.assertRaises(ValueError):
            client("/api/v4/user", body={})
        self.assertEqual(len(self.calls), 5)

    def test_each_failure_keeps_previous_snapshot(self):
        owner, issues, authored, reviews = self.data()
        self.export(owner, issues, [], [])
        before = self.feed.read_bytes()
        for code in (401, 403, 429, 500):
            for index in range(4):
                with self.subTest(code=code, index=index), self.assertRaises(apps.ExportError):
                    self.export(*self.data()[:index], code)
                self.assertEqual(self.feed.read_bytes(), before)
        self.export(owner, [], [], [])
        self.assertEqual(self.feed.read_bytes(), before)
        other = dict(id=12)
        with self.assertRaises(publish.FeedError):
            self.export(other, [dict(issues[0], assignees=[other])], [], [])
        self.assertEqual(self.feed.read_bytes(), before)

    def test_invalid_owner_role_state_and_response_shape(self):
        owner, issues, authored, reviews = self.data()
        for index, change in (
            (1, dict(assignees=[dict(id=72)])), (1, dict(state="merged")), (1, dict(id=True)),
            (2, dict(author=dict(id=72))), (2, dict(merged_at=None)), (2, dict(state="invalid")),
            (3, dict(reviewers=[])), (3, dict(reviewers=[dict(id="213")])),
            (3, dict(title=TOKEN)), (3, dict(merged_at=cases_media.WHEN)),
            (3, dict(updated_at="2026-04-02T09:00:00")),
        ):
            values = self.data()
            values[index][0].update(change)
            with self.subTest(index=index, fields=list(change)), self.assertRaises(apps.ExportError):
                self.export(*values)
            self.assertFalse(self.feed.exists())
        for bad in ([dict(id=False)], [owner, issues * 101], [owner, issues, authored, {}],
                    [owner, issues, authored, dict(errors=["incomplete"])]):
            with self.assertRaises(apps.ExportError):
                self.export(*bad)
            self.assertFalse(self.feed.exists())

    def test_empty_or_invalid_job_does_not_publish(self):
        self.assertEqual(self.export(dict(id=213), [], [], []), [])
        for change in (dict(id="other"), dict(token="bad token"), dict(output="relative")):
            with self.assertRaises((ValueError, apps.ExportError)):
                collect(self.job | change)
        self.assertFalse(self.feed.exists())


if __name__ == "__main__":
    unittest.main()
