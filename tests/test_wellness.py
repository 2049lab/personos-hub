"""Check the three personal HTTP contracts and which data crosses the worker boundary."""
from __future__ import annotations

import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from uuid import UUID

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent / "shared"
sys.path[:0] = [str(HERE), str(SHARED / "wellness"), str(SHARED / "snapshots")]
import cases_wellness as fixtures
import publish
import wellness

TOKEN = "example-api-key"


class WellnessTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.examples = fixtures.cases()
        self.wire = self.enterContext(patch.object(wellness, "HTTPSConnection"))

    def run_case(self, slug, status=200):
        fixture = self.examples[slug]
        replies = []
        for _, _, data in fixture["replies"]:
            reply = io.BytesIO(json.dumps(data).encode())
            reply.length = 0
            reply.status = status
            replies.append(reply)
        self.wire.return_value.getresponse.side_effect = replies
        wellness.export(slug, self.folder, TOKEN, **fixture["job"])
        path = self.folder / f"{slug}.posfeed"
        if not path.exists():
            return []
        data = path.read_bytes()
        for value in (TOKEN, fixtures.PRIVATE, fixtures.OWNER, fixtures.TASK, "sample-clock"):
            self.assertNotIn(value.encode(), data)
        return publish.batch(data)[0]

    def test_headers_paths_and_privacy(self):
        auth = {
            "habitica": {"x-api-user": fixtures.OWNER, "x-api-key": TOKEN,
                         "x-client": fixtures.OWNER + "-PersonOS-Hub"},
            "rescuetime": {"Authorization": "Bearer " + TOKEN},
            "hevy": {"api-key": TOKEN},
        }
        for slug, fixture in self.examples.items():
            with self.subTest(slug=slug):
                self.wire.reset_mock()
                rows = self.run_case(slug)
                self.assertEqual(len(rows), 2 if slug == "habitica" else 1)
                calls = self.wire.return_value.request.call_args_list
                self.assertEqual(len(calls), len(fixture["replies"]))
                for n, (host, command, _) in enumerate(fixture["replies"]):
                    self.assertEqual(self.wire.call_args_list[n].args, (host,))
                    self.assertEqual(self.wire.call_args_list[n].kwargs, {"timeout": 10})
                    self.assertEqual(" ".join(calls[n].args), command)
                    headers = calls[n].kwargs["headers"]
                    for name, value in auth[slug].items():
                        self.assertEqual(headers[name], value)
                    self.assertNotIn(TOKEN, command)
                if slug == "rescuetime":
                    self.assertEqual(rows[0]["title"], "RescueTime · 2026-05-04 · 6.25 h")
                if slug == "hevy":
                    self.assertEqual(rows[0]["title"], "Hevy · Workout · 20 min")
                    self.assertEqual(rows[0]["timestamp"], "2026-05-04T21:50:00Z")
                    self.assertEqual(rows[0]["text"], "Duration 1200 s · Exercises 1 · Sets 2")

    def test_account_rotation_cannot_overwrite_another_users_file(self):
        for slug, fixture in self.examples.items():
            with self.subTest(slug=slug):
                self.run_case(slug)
                dest = self.folder / f"{slug}.posfeed"
                before = dest.read_bytes()
                if slug == "hevy":
                    fixture["replies"][0][2]["data"]["id"] = fixtures.OTHER
                elif slug == "habitica":
                    fixture["job"]["account"] = fixtures.OTHER
                    for item in fixture["replies"][0][2]["data"]:
                        item["userId"] = fixtures.OTHER
                else:
                    fixture["job"]["account"] = "different-clock"
                with self.assertRaises(publish.FeedError):
                    self.run_case(slug)
                self.assertEqual(dest.read_bytes(), before)

    def test_missing_owner_or_foreign_task_fails_closed(self):
        self.examples["hevy"]["replies"][0][2]["data"]["id"] = ""
        self.examples["rescuetime"]["job"]["account"] = " "
        self.examples["habitica"]["replies"][0][2]["data"][1]["userId"] = fixtures.OTHER
        for slug in self.examples:
            with self.subTest(slug=slug), self.assertRaises(ValueError):
                self.run_case(slug)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_completed_tasks_use_individual_dates_and_stable_ids(self):
        tasks = self.examples["habitica"]["replies"][0][2]["data"]
        rows = {row["title"]: row for row in self.run_case("habitica")}
        first = rows["Order tomato seeds"]
        self.assertEqual(first["timestamp"], "2026-05-04T23:30:00Z")
        self.assertEqual(rows["Repair the garden gate"]["timestamp"], "2026-05-04T22:15:00Z")
        self.assertIn("Completed to-do", first["text"])
        tasks[0]["text"] = "  订购\n番茄种子  "
        tasks[0]["dateCompleted"] = "2026-05-06T09:30:00Z"
        tasks.reverse()
        changed = {row["id"]: row for row in self.run_case("habitica")}[first["id"]]
        self.assertEqual(changed["title"], "订购 番茄种子")
        self.assertEqual(changed["timestamp"], "2026-05-06T09:30:00Z")

    def test_full_task_page_keeps_separate_completions_even_with_same_titles(self):
        tasks = self.examples["habitica"]["replies"][0][2]["data"]
        tasks.extend(dict(tasks[1], _id=str(UUID(int=i))) for i in range(1, 29))
        rows = self.run_case("habitica")
        self.assertEqual(len({row["id"] for row in rows}), 30)
        tasks[0]["text"] = "花" * 200
        self.assertTrue(any(row["title"].endswith("…") for row in self.run_case("habitica")))

    def test_exclude_group_and_challenge_titles(self):
        tasks = self.examples["habitica"]["replies"][0][2]["data"]
        tasks[0].update(group=dict(id=fixtures.OTHER), text=fixtures.PRIVATE)
        tasks[1].update(challenge=dict(id=fixtures.OTHER), text=fixtures.PRIVATE)
        self.assertEqual(self.run_case("habitica"), [])

    def test_untrusted_or_missing_task_title_cannot_publish(self):
        tasks = self.examples["habitica"]["replies"][0][2]["data"]
        for title in (" ", None, TOKEN, "花" * 200 + TOKEN):
            tasks[1]["text"] = title
            with self.assertRaises(ValueError):
                self.run_case("habitica")
        self.assertFalse(list(self.folder.iterdir()))

    def test_empty_history(self):
        self.examples["habitica"]["replies"][0][2]["data"].clear()
        self.assertEqual(self.run_case("habitica"), [])
        self.examples["hevy"]["replies"][1][2]["workouts"].clear()
        self.examples["rescuetime"]["replies"][0][2].clear()
        self.assertEqual(self.run_case("hevy"), [])
        self.assertEqual(self.run_case("rescuetime"), [])

    def test_partial_or_invalid_responses_never_publish(self):
        self.examples["hevy"]["replies"][1][2]["workouts"][0]["end_time"] = "2000-01-01T00:00:00Z"
        self.examples["habitica"]["replies"][0][2]["data"][1]["dateCompleted"] = "2026-05-01"
        self.examples["rescuetime"]["replies"][0][2][0]["productivity_pulse"] = True
        for slug in self.examples:
            for status in (200, 302, 401, 429, 503):
                with self.subTest(slug=slug, status=status), self.assertRaises(ValueError):
                    self.run_case(slug, status)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_invalid_credentials_prevent_network_io(self):
        for slug in self.examples:
            with self.subTest(slug=slug), self.assertRaises(ValueError):
                wellness.export(slug, self.folder, TOKEN + "\nInjected: 1")
        self.wire.assert_not_called()


if __name__ == "__main__":
    unittest.main()
