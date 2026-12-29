"""Verify listener isolation, truthful elapsed time and bounded, replayable paging offline."""
from __future__ import annotations

from datetime import datetime, timezone
from http import client
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def module(name, file):
    spec = spec_from_file_location(name, file)
    value = module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


saved_path = sys.path[:]
try:
    sys.path.insert(0, str(ROOT / "shared/snapshots"))
    endpoint = module("abs_endpoint", ROOT / "shared/instances/endpoint.py")
    adapter = module("abs_account_scope", ROOT / "connectors/audiobookshelf/account_scope.py")
    fixtures = module("abs_fixtures", HERE / "cases_audiobookshelf.py")
finally:
    sys.path[:] = saved_path


class ListeningTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.cases()["audiobookshelf"]
        self.me, self.page, self.after = [data for _, _, data in self.fixture["replies"]]
        self.now = datetime.now(timezone.utc).replace(microsecond=0)
        self.book, self.episode = self.page["sessions"]
        self.calls = []

    def read(self, pages=None, scope=""):
        pages = pages or [self.page]

        def get(route, params=None):
            self.calls.append((route, params))
            if route == "/api/me":
                self.assertIsNone(params)
                return self.me if len(self.calls) == 1 else self.after
            self.assertEqual(route, "/api/me/listening-sessions")
            self.assertEqual(params, dict(itemsPerPage=50, page=len(self.calls) - 2))
            return pages[params["page"]]

        self.calls.clear()
        return adapter.read(get, scope, self.now)[1]

    def pages(self, total):
        pages = []
        for index in range((total + 49) // 50):
            items = [dict(self.book, id=f"play_{num}") for num in range(index * 50, min(total, (index + 1) * 50))]
            pages.append(dict(total=total, numPages=(total + 49) // 50, itemsPerPage=50, page=index, sessions=items))
        return pages

    def test_real_elapsed_time_stable_ids_and_minimal_fields(self):
        first = self.read()
        self.assertEqual(len(first), 2)
        self.assertEqual(first[0]["title"], "Field notes · Birdsong")
        self.assertIn("48.5 seconds", first[0]["text"])
        self.assertIn("95 seconds", first[1]["text"])
        self.assertNotIn("8201", first[1]["text"])
        stamp = datetime.fromtimestamp(self.book["startedAt"] / 1000, timezone.utc)
        self.assertEqual(first[1]["timestamp"], stamp.isoformat())
        self.assertNotIn("Private", str(first))
        self.assertNotIn("192.0.2.12", str(first))
        self.book["timeListening"] = 111
        updated = self.read()
        self.assertEqual(first[1]["id"], updated[1]["id"])
        self.assertIn("111 seconds", updated[1]["text"])

    def test_one_owner_only_including_old_rows(self):
        self.book.update(userId="another", startedAt=1)
        self.assertRaises(ValueError, self.read)
        self.book["userId"] = self.me["id"]
        self.after["id"] = "another"
        self.assertRaises(ValueError, self.read)

    def test_reject_inactive_locked_guest_invalid_or_named_scope(self):
        self.assertRaises(ValueError, self.read, scope="another")
        for update in ({"isActive": False}, {"isLocked": True}, {"type": "guest"}, {"id": ""}):
            with self.subTest(update=update):
                with patch.dict(self.me, update):
                    self.assertRaises(ValueError, self.read)
                self.assertEqual(self.calls, [("/api/me", None)])

    def test_bounded_pages_and_early_stop(self):
        self.assertEqual(len(self.read(self.pages(57))), 57)
        self.assertEqual(len(self.calls), 4)
        pages = self.pages(205)
        self.assertEqual(len(self.read(pages)), 150)
        self.assertEqual(len(self.calls), 5)
        for session in pages[0]["sessions"]:
            session.update(startedAt=1, updatedAt=2)
        self.assertEqual(self.read(pages), [])
        self.assertEqual(len(self.calls), 3)
        self.page.update(total=0, numPages=0, sessions=[])
        self.assertEqual(self.read(), [])

    def test_mismatched_duplicate_or_incomplete_pages(self):
        for change in (dict(page=0), dict(itemsPerPage=51), dict(total=52), dict(numPages=1), dict(sessions=[])):
            with self.subTest(change=change):
                pages = self.pages(51)
                pages[1].update(change)
                self.assertRaises(ValueError, self.read, pages)
        pages = self.pages(51)
        pages[1]["sessions"][0]["id"] = pages[0]["sessions"][0]["id"]
        self.assertRaises(ValueError, self.read, pages)

    def test_window_and_no_listening(self):
        cutoff = int((self.now - adapter.WINDOW).timestamp() * 1000)
        self.book.update(startedAt=cutoff, timeListening="1")
        self.assertIn("1 second", self.read()[0]["text"])
        self.book["startedAt"] -= 1000
        self.episode["timeListening"] = 0
        self.assertEqual(self.read(), [])
        self.episode.update(timeListening=8, startedAt=int(self.now.timestamp() * 1000) + 1000)
        self.assertEqual(self.read(), [])

    def test_malformed_session(self):
        for update in (dict(id=None), dict(userId=None), dict(timeListening=True), dict(timeListening=-1),
                       dict(timeListening="NaN"), dict(startedAt=None), dict(updatedAt=0)):
            with self.subTest(update=update), patch.dict(self.book, update):
                self.assertRaises(ValueError, self.read)

    def test_title_fallback_and_wire_privacy(self):
        self.book.update(displayTitle="", mediaMetadata={"title": "Ocean \n atlas", "author": "Excluded"})
        self.episode.update(displayTitle="https://example.org/token", mediaMetadata={})
        rows = self.read()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["title"], "Ocean atlas")
        self.assertNotIn("Excluded", str(rows))

    def test_instance_origin_header_and_rotation(self):
        calls = []
        case = self.fixture

        class Connection:
            def __init__(self, host, *, timeout):
                self.host, self.timeout = host, timeout

            def request(self, method, route, headers):
                host, expected, payload = case["replies"][len(calls) % 3]
                calls.append((self.host, self.timeout, method + " " + route, headers["Authorization"], host, expected))
                self.reply = BytesIO(json.dumps(payload).encode())
                self.reply.status = 200

            def getresponse(self):
                return self.reply

            def close(self):
                self.reply.close()

        with patch.object(client, "HTTPSConnection", Connection), tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "audiobookshelf.posfeed"
            first = None
            for secret in ("fixture-one", "fixture-two"):
                job = dict(case["job"], output=folder, token=secret, id="audiobookshelf")
                endpoint.run(job, adapter)
                data = file.read_bytes()
                for banned in (secret, "listener_1", "play_1", "Private", "192.0.2.12", "example.org"):
                    self.assertNotIn(banned.encode(), data)
                if first:
                    self.assertEqual(first, data)
                first = data
                for real, timeout, route, header, host, expected in calls[-3:]:
                    self.assertEqual((real, route, header), (host, expected, "Bearer " + secret))
                    self.assertGreater(timeout, 0)
            for url in ("https://listen.example.org#other", "http://listen.example.org", "https://user@host.example"):
                with self.subTest(url=url), self.assertRaises(ValueError):
                    endpoint.run(dict(job, account=url), adapter)
            self.assertEqual(len(calls), 6)
