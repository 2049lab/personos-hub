"""Check owner, subscription, request and publication boundaries using fictional data."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "shared/snapshots"), str(ROOT / "connectors/wanikani")]
from cases_wanikani import HOST, OWNER, cases, statistic, subject
import wanikani
from worker_transport import Reply


TOKEN = "example-test-token"


class WaniKaniTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(timezone.utc)
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.profile, self.one, self.two, self.names = [r[2] for r in cases()["wanikani"]["replies"]]

    def api(self):
        return Mock(get=Mock(side_effect=[self.profile, self.one, self.two, self.names]))

    def test_read_only_origin_and_authorization(self):
        with patch.object(wanikani, "HTTPSConnection") as transport:
            connection = transport.return_value
            response = Reply(json.dumps(self.profile).encode())
            response.status = 200
            connection.getresponse.return_value = response
            self.assertEqual(wanikani.Reader(TOKEN).get("/v2/user"), self.profile)
            transport.assert_called_once_with(HOST, timeout=10)
            self.assertEqual(connection.request.call_args.args, ("GET", "/v2/user"))
            headers = connection.request.call_args.kwargs["headers"]
            self.assertEqual(headers["Authorization"], "Bearer " + TOKEN)
            self.assertEqual(headers["Wanikani-Revision"], "20170710")
            for bad in ("", "a\r\nInjected", None):
                with self.assertRaises(ValueError):
                    wanikani.Reader(bad)
            self.assertEqual(transport.call_count, 1)

    def test_rebuilds_cursor_and_enforces_level_and_time_filters(self):
        self.one["pages"]["next_url"] += "&hidden=true&updated_after=bad&untrusted=1"
        api = self.api()
        rows = wanikani.collect(api, self.now)
        self.assertEqual([r["id"] for r in rows], ["subject-21", "subject-23"])
        self.assertEqual(rows[0]["account"], sha256(f"wanikani/{OWNER}".encode()).hexdigest())
        self.assertNotIn("读音", rows[1]["text"])
        for raw in ("sample_learner", "excluded lesson", OWNER):
            self.assertNotIn(raw, json.dumps(rows))
        calls = api.get.call_args_list
        for call in calls[1:3]:
            self.assertEqual(call.args, ("/v2/review_statistics",))
            self.assertEqual(datetime.fromisoformat(call.kwargs["updated_after"]), self.now - timedelta(days=7))
            self.assertEqual(call.kwargs["hidden"], "false")
            self.assertNotIn("untrusted", call.kwargs)
        self.assertEqual(calls[2].kwargs["page_after_id"], 9021)
        self.assertEqual(calls[3].kwargs, dict(ids="21,23", levels="1,2,3", hidden="false"))

    def test_hidden_stale_or_unattempted_items_need_no_subject_request(self):
        self.one["data"][0]["data"]["hidden"] = True
        self.two["data"][0]["data"].update(meaning_correct=0, meaning_incorrect=0)
        self.two["data"].append(statistic(77, "vocabulary", self.now - timedelta(days=8)))
        api = self.api()
        with patch.object(wanikani, "Reader", return_value=api):
            self.assertEqual(wanikani.export(self.folder, TOKEN), 0)
        self.assertEqual(api.get.call_count, 3)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_no_cross_account_overwrite_and_stable_token_rotation(self):
        with patch.object(wanikani, "Reader", side_effect=lambda _: self.api()):
            self.assertEqual(wanikani.export(self.folder, TOKEN), 2)
            path = self.folder / "wanikani.posfeed"
            original = path.read_bytes()
            self.profile["data"]["username"] = "renamed"
            self.assertEqual(wanikani.export(self.folder, "rotated-token"), 2)
            self.assertEqual(path.read_bytes(), original)
            self.profile["data"]["id"] = OWNER[:-1] + "2"
            with self.assertRaises(ValueError):
                wanikani.export(self.folder, TOKEN)
            self.assertEqual(path.read_bytes(), original)

    def test_rejects_bad_identity_before_stats(self):
        for value in ("display-name", "0" * 32):
            self.profile["data"]["id"] = value
            api = self.api()
            with self.assertRaises(ValueError):
                wanikani.collect(api, self.now)
            self.assertEqual(api.get.call_count, 1)

    def test_denial_or_bad_payload_on_later_request_never_publishes(self):
        for status, body in ((429, b'{}'), (302, b'{}'), (200, b'{"object":"collection","object":"oops"}')):
            response = Reply(body)
            response.status = status
            with patch.object(wanikani, "HTTPSConnection") as transport:
                replies = [Reply(json.dumps(value).encode()) for value in [self.profile, self.one]]
                for good in replies:
                    good.status = 200
                transport.return_value.getresponse.side_effect = [*replies, response]
                with self.assertRaises(ValueError):
                    wanikani.export(self.folder, TOKEN)
            self.assertEqual(list(self.folder.iterdir()), [])

    def test_untrusted_or_repeated_cursor(self):
        for url in ("https://example.invalid/v2/review_statistics?page_after_id=1",
                    "https://api.wanikani.com/v2/subjects?page_after_id=2",
                    "http://api.wanikani.com/v2/review_statistics?page_after_id=3",
                    "https://api.wanikani.com/v2/review_statistics?page_after_id=3&page_after_id=4"):
            self.one["pages"]["next_url"] = url
            api = self.api()
            with self.assertRaises(ValueError):
                wanikani.collect(api, self.now)
            self.assertEqual(api.get.call_count, 2)
        self.one["pages"]["next_url"] = "https://api.wanikani.com/v2/review_statistics?page_after_id=5"
        self.two["pages"]["next_url"] = self.one["pages"]["next_url"]
        with self.assertRaises(ValueError):
            wanikani.collect(self.api(), self.now)

    def test_only_authorized_matching_subjects(self):
        self.names["data"].pop(0)
        self.assertEqual(len(wanikani.collect(self.api(), self.now)), 1)
        locked = subject(21, "kanji", "山")
        locked["data"]["level"] = 4
        for item in (subject(1, "kanji", "山"), subject(21, "vocabulary", "山"),
                     subject(21, "kanji", TOKEN), locked):
            self.names["data"] = [item]
            with patch.object(wanikani, "Reader", return_value=self.api()), self.assertRaises(ValueError):
                wanikani.export(self.folder, TOKEN)
            self.assertEqual(list(self.folder.iterdir()), [])

    def test_capacity_selects_recent_across_two_pages(self):
        self.one["data"] = [statistic(key, "vocabulary", self.now - timedelta(minutes=key))
                            for key in range(1, 501)]
        self.two["data"] = [statistic(501, "kana_vocabulary", self.now)]
        self.two["pages"]["next_url"] = "https://api.wanikani.com/v2/review_statistics?page_after_id=9999"
        api = Mock(get=Mock(side_effect=[self.one, self.two]))
        records = wanikani.statistics(api, self.now)
        self.assertEqual(list(records), [501, *range(1, 100)])
        self.assertEqual(api.get.call_count, 2)

    def test_invalid_counts_and_timestamps(self):
        item = self.one["data"][0]
        for value in (-1, False, "9"):
            item["data"]["reading_incorrect"] = value
            with self.assertRaises(ValueError):
                wanikani.collect(self.api(), self.now)
        item["data"]["reading_incorrect"] = 1
        item["data_updated_at"] = "2026-01-01T00:00:00"
        with self.assertRaises(ValueError):
            wanikani.collect(self.api(), self.now)


if __name__ == "__main__":
    unittest.main()
