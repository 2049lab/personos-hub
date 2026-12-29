"""Offline task snapshots with scoped members, recurrence and partial failure."""
from __future__ import annotations

from contextlib import ExitStack
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "shared"), str(ROOT / "shared/snapshots"), str(ROOT / "tests")]
from cases_dida import cases
from dida import account_scope
import publish


class Reply(io.BytesIO):
    @property
    def length(self):
        return len(self.getbuffer()) - self.tell()


class TaskTests(unittest.TestCase):
    def setUp(self):
        contexts = ExitStack()
        self.addCleanup(contexts.close)
        self.folder = Path(contexts.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.cases = cases()
        self.token = "example-token-dida"
        self.account = "garden-fixture"
        self.now = datetime(2026, 12, 20, 5, 0, tzinfo=timezone.utc)
        contexts.enter_context(patch.object(account_scope, "now", return_value=self.now))
        self.connect = contexts.enter_context(patch.object(account_scope, "HTTPSConnection"))
        self.conn = self.connect.return_value
        for case in self.cases.values():
            case["replies"][1][2][0]["completedTime"] = "2026-12-19T20:35:31.123+0800"
        self.replies = self.cases["dida"]["replies"]
        self.opened, self.done, self.personal, self.shared = [r[2] for r in self.replies]

    def run_case(self, slug="dida", failure=None):
        self.connect.reset_mock()
        replies = self.cases[slug]["replies"]
        wire = []
        for index, (_, _, data) in enumerate(replies):
            response = Reply(data if isinstance(data, bytes) else json.dumps(data).encode())
            response.status = failure[1] if failure and failure[0] == index else 200
            wire.append(response)
        self.conn.getresponse.side_effect = wire
        count = account_scope.export(slug, self.folder, self.token, self.account)
        self.connect.assert_called_once_with(replies[0][0], timeout=10)
        self.assertEqual(self.conn.request.call_count, len(replies))
        for call, (_, path, _) in zip(self.conn.request.call_args_list, replies):
            self.assertEqual(" ".join(call.args), path)
            headers = call.kwargs["headers"]
            self.assertEqual(headers["Authorization"], "Bearer " + self.token)
            if call.args[0] == "POST":
                self.assertEqual(headers["Content-Type"], "application/json")
        if not count:
            return []
        raw = (self.folder / (slug + ".posfeed")).read_bytes()
        for value in (self.account, self.token, "@example.invalid", "Private", "FREQ="):
            self.assertNotIn(value.encode(), raw)
        rows, identity = publish.batch(raw)
        self.assertEqual(len(rows), count)
        self.assertEqual(identity, (slug, sha256((slug + "/" + self.account).encode()).hexdigest()))
        return rows

    def test_fixed_hosts_time_range_and_token_rotation(self):
        for slug in self.cases:
            with self.subTest(slug=slug):
                rows = self.run_case(slug)
                self.assertEqual(len(rows), 3)
                opened, done = self.conn.request.call_args_list[:2]
                self.assertEqual(json.loads(opened.kwargs["body"]), {"status": [0], "kind": ["TEXT", "CHECKLIST"]})
                self.assertEqual(json.loads(done.kwargs["body"]), {
                    "startDate": "2026-12-13T05:00:00.000+0000",
                    "endDate": "2026-12-20T05:00:00.000+0000",
                })
                self.token += "-renewed"
                self.assertEqual(self.run_case(slug), rows)
        self.account = "different-login"
        with self.assertRaises(publish.FeedError):
            self.run_case()

    def test_shared_personal_filter_and_inbox(self):
        self.opened += [
            dict(self.opened[1], id="other", title="Private", assigneeUsername="other@example.invalid"),
            dict(self.opened[1], id="shared-all", title="Private", assigneeUsername=None),
            dict(self.opened[0], id="note", title="Private", kind="NOTE"),
            dict(self.opened[0], id="dropped", title="Private", status=-1),
            dict(self.opened[0], id="inbox", title="Collect seeds", projectId="inbox847642"),
        ]
        rows = self.run_case()
        self.assertEqual([r["title"] for r in rows], ["Water basil", "Repot mint", "Collect seeds", "Water basil"])
        self.shared[0].pop("self")
        self.assertNotIn("Repot mint", str(self.run_case()))

    def test_membership_budget_and_invalid_self_response(self):
        self.opened.append(dict(self.opened[0], projectId="later", id="ignored", title="Private"))
        with patch.object(account_scope, "MAX_PROJECTS", 2):
            self.assertEqual(len(self.run_case()), 3)
        self.shared[1]["self"] = True
        with self.assertRaises(ValueError):
            self.run_case()

    def test_different_task_ids_cannot_mask_an_oversized_page(self):
        self.opened[:] = [dict(self.opened[0], id=str(i)) for i in range(201)]
        with self.assertRaises(ValueError):
            self.run_case()
        self.assertEqual(self.conn.request.call_count, 1)
        self.assertFalse(list(self.folder.iterdir()))

    def test_recurrences_use_unambiguous_normalized_instants(self):
        self.done += [
            dict(self.done[0], completedTime="2026-12-19T12:35:31.123Z"),  # duplicate
            dict(self.done[0], completedTime="2026-12-19T12:35:31.456Z"),
            dict(self.done[0], completedTime="2026-12-13T05:00:00Z"),  # inclusive
            dict(self.done[0], completedTime="2026-12-13T04:59:59Z"),
            dict(self.done[0], completedTime="2026-12-20T05:00:01Z"),
        ]
        rows = self.run_case()
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows[2]["timestamp"], "2026-12-19T12:35:31+00:00")
        self.assertEqual(rows[2]["timestamp"], rows[3]["timestamp"])
        self.assertEqual(len({r["id"] for r in rows}), 5)

    def test_edits_and_all_day_deadline(self):
        first = self.run_case()[0]
        self.opened[0].update(title="Water mint", dueDate="2026-12-25T16:00:00+0000",
                              timeZone="Asia/Shanghai", isAllDay=True, items=[{"title": "Private"}])
        latest = self.run_case()[0]
        self.assertEqual(latest["id"], first["id"])
        self.assertEqual(latest["title"], "Water mint")
        self.assertIn("Due · 2026-12-26", latest["text"])
        self.assertIn("Open on", latest["text"])

    def test_no_rows_no_publication(self):
        self.opened.clear()
        self.done.clear()
        self.replies[2:] = []
        self.assertEqual(self.run_case(), [])
        self.assertFalse(list(self.folder.iterdir()))

    def test_revocation_or_redirect_cannot_publish_partial_batch(self):
        for failure in ((1, 401), (0, 302), (1, 429), (2, 403), (3, 503)):
            with self.subTest(failure=failure), self.assertRaises(ValueError):
                self.run_case(failure=failure)
            self.assertEqual(self.conn.request.call_count, failure[0] + 1)
        self.assertFalse(list(self.folder.iterdir()))

    def test_bad_grants_and_paths(self):
        for slug, token, account in (("unknown", self.token, self.account), ("dida", "abc\r\nother-header", self.account),
                                     ("ticktick", self.token, " "), ("dida", self.token, self.token)):
            with self.assertRaises(ValueError):
                account_scope.export(slug, self.folder, token, account)
        self.connect.assert_not_called()
        self.opened[0]["projectId"] = "../../other"
        with self.assertRaises(ValueError):
            self.run_case()
        self.assertEqual(self.conn.request.call_count, 2)
        self.assertFalse(list(self.folder.iterdir()))

    def test_untrusted_data_and_duplicate_keys_fail_atomically(self):
        saved = self.done[0].copy()
        for patch_data in (dict(title=self.token), dict(completedTime="2026-12-20T04:00:00"), dict(status=True)):
            self.done[0] = dict(saved, **patch_data)
            with self.assertRaises(ValueError):
                self.run_case()
        self.replies[1] = (*self.replies[1][:2], b'[{"id":1,"id":2}]')
        with self.assertRaises(ValueError):
            self.run_case()
        self.assertFalse(list(self.folder.iterdir()))


if __name__ == "__main__":
    unittest.main()
