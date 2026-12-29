"""Keep account isolation, paging and fail-closed snapshots verifiable without live bookmarks."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "shared/snapshots")]
import cases_linkding
import publish


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


adapter = module("linkding_reader", "connectors/linkding/account_scope.py")
instance = module("linkding_endpoint", "shared/instances/endpoint.py")


class LinkdingTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(timezone.utc)
        case = cases_linkding.cases()["linkding"]
        self.active, self.archive = [r[2] for r in case["replies"]]
        self.item = self.active["results"][0]
        self.calls = []
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.job = dict(case["job"], id="linkding", token="fake-user-token", output=str(self.folder))

    def read(self, *pages, label="my-home.1"):
        pending = list(pages)

        def get(path, params):
            self.calls.append((path, params))
            return pending.pop(0)

        owner, rows = adapter.read(get, label, self.now)
        self.assertEqual(owner, label)
        self.assertFalse(pending)
        return rows

    def test_owned_routes_and_minimal_fields(self):
        first, second = self.read(self.active, self.archive)
        self.assertEqual([path for path, _ in self.calls], ["/api/bookmarks/", "/api/bookmarks/archived/"])
        expected_since = self.now - timedelta(days=30)
        for _, query in self.calls:
            self.assertEqual((query["limit"], query["offset"], query["sort"]), (100, 0, "modified_desc"))
            self.assertEqual((query["shared"], query["unread"]), ("off", "off"))
            self.assertLess(abs((datetime.fromisoformat(query["modified_since"]) - expected_since).total_seconds()), 1)
        self.assertEqual(first["id"], "123")
        self.assertIn("待读", first["text"])
        self.assertIn("已归档", second["text"])
        self.assertNotIn("已读", second["text"])
        self.assertIn("garden.example.invalid", first["text"])
        self.assertNotIn("excluded", json.dumps([first, second]))
        self.assertNotIn("private", json.dumps([first, second]))

    def test_ignore_next_url_and_deduplicate_newer_archive_state(self):
        self.active.update(count=2, next="https://other.example.invalid/never-follow")
        replacement = dict(self.item, is_archived=True, unread=False, title="Archived title",
                           date_modified=(self.now - timedelta(minutes=1)).isoformat())
        second = dict(count=2, results=[dict(self.item, id=125)], next=None)
        rows = self.read(self.active, second, dict(count=1, results=[replacement]))
        self.assertEqual([r["id"] for r in rows], ["123", "125"])
        self.assertEqual(rows[0]["title"], "Archived title")
        self.assertIn("已归档", rows[0]["text"])
        self.assertEqual(self.calls[1][0], "/api/bookmarks/")
        self.assertEqual(self.calls[1][1]["offset"], 1)

    def test_bounded_read_and_old_records(self):
        pages = [dict(count=900, results=[dict(self.item, id=i + j + 1001) for j in range(100)])
                 for i in (0, 100, 200)]
        result = self.read(*pages, self.archive)
        self.assertEqual((len(self.calls), len(result)), (4, 301))
        for days in (30, 31, -1):
            self.item.update(date_modified=(self.now - timedelta(days=days)).isoformat())
            self.assertEqual(self.read(self.active, dict(count=0, results=[])), [])

    def test_credentials_unsafe_links_and_fallback_titles(self):
        sample = dict(self.item, title="https://secret.example.invalid?excluded=secret")
        urls = ["mailto:excluded@example.invalid", "https://user:password@excluded.invalid",
                "javascript:alert(1)", "https://[invalid", "https://example.invalid/%20?private=1"]
        rows = self.read(dict(count=len(urls), results=[dict(sample, url=url, id=i + 1) for i, url in enumerate(urls)]),
                         dict(count=0, results=[]))
        self.assertEqual([r["title"] for r in rows], ["example.invalid"])
        self.assertNotIn("private", rows[0]["text"])

    def test_label_required_before_network(self):
        for label in ("", " ", "../another", "user,name", "abc#123", "z" * 65):
            with self.subTest(label=label), self.assertRaises(ValueError):
                self.read(label=label)
        self.assertFalse(self.calls)

    def test_malformed_or_wrong_archive_fails(self):
        for page in (dict(count=True, results=[]), dict(count=4, results=[]),
                     dict(count=1, results=[self.item]), dict(error="denied", count=0, results=[])):
            with self.subTest(page=page), self.assertRaises(ValueError):
                self.read(self.active, page)
        archived = self.archive["results"][0]
        for change in (dict(date_modified="2026-12-01"), dict(id=True), dict(unread="no"), dict(is_archived=1)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.read(self.active, dict(count=1, results=[dict(archived, **change)]))

    def run_job(self, *pages, **changes):
        pending = list(pages)
        job = dict(self.job, **changes)
        case = self

        def connect(authority, *, timeout):
            case.assertEqual(authority, "bookmarks.example.invalid")
            case.assertLessEqual(timeout, 30)

            class Connection:
                def request(self, method, path, headers):
                    case.assertEqual(method, "GET")
                    case.assertEqual(headers["Authorization"], "Token " + job["token"])
                    case.assertNotIn(job["token"], path)
                    case.assertNotIn("gardener", path)
                    route = urlsplit(path)
                    case.assertTrue(route.path.startswith("/library/api/bookmarks/"))
                    case.assertEqual(parse_qs(route.query)["limit"], ["100"])

                def getresponse(self):
                    page = pending.pop(0)
                    reply = io.BytesIO(json.dumps(page).encode())
                    reply.status = page if type(page) is int else 200
                    return reply

                def close(self):
                    pass

            return Connection()

        with patch.object(instance.client, "HTTPSConnection", connect):
            instance.run(job, adapter)
        self.assertFalse(pending)
        feed = self.folder / "linkding.posfeed"
        if feed.exists():
            data = feed.read_bytes()
            for term in (b"excluded", b"gardener", job["token"].encode()):
                self.assertNotIn(term, data)
            return publish.batch(data)[0]

    def test_labels_isolate_accounts_and_token_rotation_keeps_identity(self):
        rows = self.run_job(self.active, self.archive)
        self.assertEqual(rows, self.run_job(self.active, self.archive, token="rotated-key"))
        (self.folder / "linkding.posfeed").unlink()
        other = self.run_job(self.active, self.archive, account="https://bookmarks.example.invalid/library#other")
        for field in ("account", "id"):
            self.assertNotEqual(rows[0][field], other[0][field])

    def test_no_partial_feed_on_failure_or_empty_results(self):
        for error in (301, 403, 429, 500):
            with self.subTest(status=error), self.assertRaises(ValueError):
                self.run_job(self.active, error)
        nothing = dict(count=0, results=[])
        self.assertIsNone(self.run_job(nothing, nothing))
        self.assertFalse(list(self.folder.iterdir()))
