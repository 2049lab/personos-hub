"""Exercise read-only personal library grants with synthetic HTTP responses."""
from __future__ import annotations

from hashlib import sha256
import importlib.util
from io import BytesIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
original_path = sys.path[:]
try:
    sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "shared/snapshots")]
    from cases_reading import cases
    spec = importlib.util.spec_from_file_location("reading_collect", ROOT / "shared/reading/collect.py")
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
finally:
    sys.path[:] = original_path

TOKEN = "example-test-token"


class ReadingTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()
        self.cases = cases()
        self.calls = []

    def run_worker(self, slug, token=TOKEN, status=200):
        replies = iter(self.cases[slug]["replies"])
        calls = self.calls

        class Reply(BytesIO):
            @property
            def length(self):
                return len(self.getbuffer()) - self.tell() + (1 if status == "truncated" else 0)

        class Connection:
            def __init__(self, host, *, timeout):
                self.host = host
                self.timeout = timeout

            def request(self, method, url, *, headers):
                calls.append((self.host, self.timeout, method, url, headers))
                _, _, payload = next(replies)
                self.reply = Reply(json.dumps(payload).encode())
                self.reply.status = 200 if status == "truncated" else status

            def getresponse(self):
                return self.reply

            def close(self):
                self.reply.close()

        with patch.object(reader, "HTTPSConnection", Connection):
            return reader.export(slug, self.folder, token)

    def test_header_only_fixed_hosts_filtered_fields_and_token_rotation(self):
        for slug, case in self.cases.items():
            with self.subTest(slug=slug):
                self.calls.clear()
                self.assertEqual(self.run_worker(slug), 1)
                self.assertEqual(len(self.calls), 2)
                for (host, timeout, method, path, headers), (official, route, _) in zip(self.calls, case["replies"]):
                    self.assertEqual(host, official)
                    self.assertTrue(0 < timeout <= 15)
                    self.assertEqual(method, "GET")
                    self.assertTrue(("GET " + path).startswith(route))
                    self.assertNotIn(TOKEN, path)
                    if slug == "zotero":
                        self.assertEqual(headers["Zotero-API-Version"], "3")
                        self.assertEqual(headers["Zotero-API-Key"], TOKEN)
                    elif slug == "miniflux":
                        self.assertEqual(headers["X-Auth-Token"], TOKEN)
                    else:
                        self.assertEqual(headers["Authorization"], "Bearer " + TOKEN)
                target = self.folder / f"{slug}.posfeed"
                payload = target.read_bytes()
                self.assertNotRegex(payload, rb"hidden|secret|token=|example-test-token|owner1")
                row, = json.loads(payload)
                owner = "owner1" if slug == "karakeep" else "123"
                self.assertEqual(row["account"], sha256(f"{slug}/{owner}".encode()).hexdigest())
                if slug != "zotero":
                    self.assertIn("https://journal.invalid/fieldwork", row["text"])
                if slug != "instapaper":
                    self.assertEqual(row["timestamp"], "2026-05-13T08:25:30Z")
                self.run_worker(slug, "rotated-example-key")
                self.assertEqual(payload, target.read_bytes())

    def test_no_redirects_and_no_injected_headers(self):
        for slug in self.cases:
            with self.subTest(slug=slug):
                self.calls.clear()
                with self.assertRaises(ValueError):
                    self.run_worker(slug, "fake\r\nX-Other: injected")
                self.assertEqual(self.calls, [])
                with self.assertRaises(ValueError):
                    self.run_worker(slug, status=307)
                self.assertEqual(len(self.calls), 1)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_wrong_library_or_account_aborts_before_publishing(self):
        self.cases["zotero"]["replies"][1][2][0]["library"]["type"] = "group"
        self.cases["miniflux"]["replies"][1][2]["entries"][0]["user_id"] = 999
        self.cases["karakeep"]["replies"][1][2]["bookmarks"][0]["userId"] = "other"
        for slug in ("zotero", "miniflux", "karakeep"):
            with self.subTest(slug=slug), self.assertRaises(ValueError):
                self.run_worker(slug)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_zotero_rejects_missing_personal_scope_and_path_injection_before_listing(self):
        info = self.cases["zotero"]["replies"][0][2]
        info["access"]["user"]["library"] = False
        with self.assertRaises(ValueError):
            self.run_worker("zotero")
        info["access"]["user"]["library"] = True
        info["userID"] = "123/../groups/4"
        with self.assertRaises(ValueError):
            self.run_worker("zotero")
        self.assertEqual([c[3] for c in self.calls], ["/keys/current", "/keys/current"])

    def test_empty_scope_and_untrusted_saved_links(self):
        bookmarks = self.cases["instapaper"]["replies"][1][2]["bookmarks"]
        for url in ("file:///example", "https://login:password@journal.invalid/", "instapaper://private-content/1"):
            bookmarks[0]["url"] = url
            self.assertEqual(self.run_worker("instapaper"), 0)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_secret_echo_and_duplicates_never_replace_good_snapshot(self):
        self.run_worker("instapaper")
        target = self.folder / "instapaper.posfeed"
        before = target.read_bytes()
        records = self.cases["instapaper"]["replies"][1][2]["bookmarks"]
        records[0]["author"] = TOKEN
        with self.assertRaises(ValueError):
            self.run_worker("instapaper")
        records[0]["author"] = "River"
        records.append(records[0])
        with self.assertRaises(ValueError):
            self.run_worker("instapaper")
        self.assertEqual(before, target.read_bytes())


    def test_bounded_offset_and_start_pages(self):
        for slug, field, offset in [("instapaper", "bookmarks", "offset"),
                                    ("miniflux", "entries", "offset"), ("zotero", None, "start")]:
            with self.subTest(slug=slug):
                self.calls.clear()
                replies = self.cases[slug]["replies"]
                host, path, first = replies.pop()
                template = first[field][0] if field else first[0]
                for page in range(3):
                    batch = []
                    for i in range(page * 49, page * 49 + 50):
                        if field:
                            batch.append(template | {"id": i + 1})
                        else:
                            key = f"KEY{i}"
                            batch.append(template | {"key": key, "data": template["data"] | {"key": key}})
                    replies.append((host, path, {field: batch, "total": 600} if field else batch))
                self.assertEqual(self.run_worker(slug), 148)
                self.assertEqual(len(self.calls), 4)
                for i in (1, 2):
                    params = parse_qs(urlsplit(self.calls[i+1][3]).query)
                    self.assertEqual(params[offset], [str(i*50)])
                    self.assertEqual(params["limit"], ["50"])

    def test_cursor_remains_on_origin_and_next_page_failure_preserves_snapshot(self):
        slug = "karakeep"
        self.run_worker(slug)
        target = self.folder / "karakeep.posfeed"
        before = target.read_bytes()
        replies = self.cases[slug]["replies"]
        host, path, page = replies[-1]
        cursor = "opaque+cursor/with?parameters&and=padding"
        page["nextCursor"] = cursor
        second = page["bookmarks"][0] | {"id": "next", "userId": "other"}
        replies.append((host, path, {"bookmarks": [second], "nextCursor": None}))
        with self.assertRaises(ValueError):
            self.run_worker(slug)
        self.assertEqual(target.read_bytes(), before)
        self.assertEqual(self.calls[-1][0], host)
        self.assertEqual(parse_qs(urlsplit(self.calls[-1][3]).query)["cursor"], [cursor])
        second["userId"] = "owner1"
        self.assertEqual(self.run_worker(slug), 2)
        replies[-1][2]["nextCursor"] = cursor
        with self.assertRaises(ValueError):
            self.run_worker(slug)

    def test_private_upload_categories_excluded_even_with_a_link(self):
        items = self.cases["instapaper"]["replies"][1][2]["bookmarks"]
        items.extend(items[0] | {"category": value, "id": 100 + value}
                     for value in (1, 3, 5, 6, 7))
        self.assertEqual(self.run_worker("instapaper"), 1)

    def test_truncated_response_cannot_publish(self):
        for slug in self.cases:
            with self.subTest(slug=slug), self.assertRaises(ValueError):
                self.run_worker(slug, status="truncated")
        self.assertFalse(list(self.folder.iterdir()))


if __name__ == "__main__":
    unittest.main()
