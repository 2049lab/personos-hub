"""Exercise account identity, privacy filters and failure handling without a network."""
from __future__ import annotations

from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "shared/planning"), str(ROOT / "shared/snapshots"), str(ROOT / "tests")]
from cases_planning import cases
import planning
import publish


class Planning(unittest.TestCase):
    def setUp(self):
        contexts = ExitStack()
        self.addCleanup(contexts.close)
        self.cases = cases()
        self.token = "fixture+planning/key"
        self.folder = Path(contexts.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.start = datetime(2026, 5, 1, tzinfo=timezone(timedelta(hours=8)))
        self.clock = contexts.enter_context(patch.object(planning, "day_start", return_value=self.start))
        self.sleep = contexts.enter_context(patch.object(planning, "sleep"))
        self.connect = contexts.enter_context(patch.object(planning, "HTTPSConnection"))
        self.requests = []

    def run_case(self, slug, status=200, raw=None):
        case = self.cases[slug]
        connections = []
        for host, command, body in case["replies"]:
            response = io.BytesIO(raw if raw is not None else json.dumps(body).encode())
            response.status = status
            response.length = 0
            connection = Mock()
            connection.getresponse.return_value = response
            connections.append(connection)
        self.connect.side_effect = connections
        count = planning.export(slug, self.folder, self.token, **case["job"])
        self.requests = [c.request.call_args for c in connections]
        for request, (host, command, _) in zip(self.requests, case["replies"]):
            self.assertTrue(" ".join(request.args).startswith(command))
        path = self.folder / (slug + ".posfeed")
        if not count:
            self.assertFalse(path.exists())
            return []
        feed = path.read_bytes()
        self.assertNotIn(self.token.encode(), feed)
        rows, _ = publish.batch(feed)
        self.assertEqual(len(rows), count)
        return rows

    def test_marvin_filters_and_scope(self):
        slug = "amazingmarvin"
        tasks = self.cases[slug]["replies"][1][2]
        tasks += [dict(_id="z", db="Tasks", deletedAt=1, title="Deleted"),
                  dict(_id="y", db="Categories", type="category", title="Private category")]
        rows = self.run_case(slug)
        self.sleep.assert_called_once_with(3)
        self.assertEqual([r["id"] for r in rows], ["plan1", "plan2"])
        self.assertIn("Project · completed", rows[1]["text"])
        for request in self.requests:
            self.assertEqual(request.kwargs["headers"]["X-API-Token"], self.token)
            self.assertNotIn("X-Full-Access-Token", request.kwargs["headers"])
        self.assertEqual(self.requests[-1].args, ("GET", "/api/todayItems?date=2026-05-01"))
        self.assertNotIn("Private", str(rows))
        self.assertNotIn("example.invalid", str(rows))
        self.assertEqual(rows[0]["timestamp"], self.start.isoformat())
        tasks[0]["done"] = True
        updated = self.run_case(slug)
        self.assertEqual(updated[0]["id"], rows[0]["id"])
        self.assertIn("completed", updated[0]["text"])
        self.cases[slug]["replies"][0][2]["userId"] = "998"
        with self.assertRaises(publish.FeedError):
            self.run_case(slug)

    def test_habitify_daily_identity_and_progress(self):
        slug = "habitify"
        rows = self.run_case(slug)
        self.assertEqual(self.requests[0].args, ("GET", "/v2/habits/journal?date=2026-05-01"))
        self.assertEqual(self.requests[0].kwargs["headers"]["X-API-Key"], self.token)
        self.assertNotIn("fixture-gardener", str(rows))
        habit = self.cases[slug]["replies"][0][2]["data"][0]
        self.assertIn("Habit to build", rows[0]["text"])
        habit.update(type="bad", status="skipped", progress=None, notes="Private note")
        self.token = "new-fixture-key"
        edited = self.run_case(slug)
        self.assertEqual(edited[0]["id"], rows[0]["id"])
        self.assertEqual(edited[0]["account"], rows[0]["account"])
        self.assertIn("skipped", edited[0]["text"])
        self.assertIn("Habit to break", edited[0]["text"])
        self.assertNotIn("Private", str(edited))
        self.clock.return_value = self.start + timedelta(days=1)
        self.assertNotEqual(self.run_case(slug)[0]["id"], rows[0]["id"])
        self.cases[slug]["job"]["account"] = "other-gardener"
        with self.assertRaises(publish.FeedError):
            self.run_case(slug)

    def test_beeminder_minimal_measurement_and_window(self):
        slug = "beeminder"
        goals = self.cases[slug]["replies"][0][2]["goals"]
        points = goals[0]["datapoints"]
        points.extend([dict(points[0], updated_at=1), dict(points[0], is_dummy=True),
                       dict(points[0], is_initial=True), dict(points[0], creator="other_member")])
        goals.append(dict(goals[0], id="empty", datapoints=[]))
        rows = self.run_case(slug)
        self.assertEqual(len(rows), 2)
        query = parse_qs(urlsplit(self.requests[0].args[1]).query)
        self.assertEqual(query["auth_token"], [self.token])
        self.assertNotIn("skinny", query)
        self.assertEqual(query["emaciated"], ["true"])
        self.assertAlmostEqual(int(query["diff_since"][0]), goals[0]["updated_at"] - 604800, delta=5)
        self.assertNotIn("Private", str(rows))
        self.assertNotIn("fixture_gardener", str(rows))
        self.assertEqual(datetime.fromisoformat(rows[0]["timestamp"]).timestamp(),
                         points[0]["timestamp"])
        self.assertEqual(datetime.fromisoformat(rows[1]["timestamp"]).timestamp(), points[1]["timestamp"])
        self.assertIn(datetime.strptime(points[1]["daystamp"], "%Y%m%d").date().isoformat(), rows[1]["text"])
        goals[0]["slug"] = "new-label"
        self.assertEqual(self.run_case(slug), rows)
        points[0]["value"] = 4
        updated = self.run_case(slug)
        self.assertEqual(rows[0]["id"], updated[0]["id"])
        self.assertIn("4 trays", updated[0]["text"])

    def test_beeminder_honors_odometer_start_and_rejects_broken_measurement(self):
        slug = "beeminder"
        goal = self.cases[slug]["replies"][0][2]["goals"][0]
        goal.update(goal_type="biker")
        goal["datapoints"][0].update(is_initial=True)
        self.assertEqual(len(self.run_case(slug)), 2)
        old_feed = (self.folder / "beeminder.posfeed").read_bytes()
        goal["datapoints"][1].update(value=float("nan"))
        with self.assertRaises(ValueError):
            self.run_case(slug)
        self.assertEqual((self.folder / "beeminder.posfeed").read_bytes(), old_feed)

    def test_invalid_credentials_never_make_requests(self):
        for slug in [*self.cases, "other"]:
            with self.assertRaises(ValueError):
                planning.export(slug, self.folder, "token\r\nExample: invalid")
        with self.assertRaises(ValueError):
            planning.export("habitify", self.folder, self.token)
        with self.assertRaises(ValueError):
            planning.export("other", self.folder, self.token)
        self.connect.assert_not_called()

    def test_redirect_error_and_invalid_json_fail_closed(self):
        for slug in self.cases:
            for status in (301, 307, 403, 429, 503):
                with self.subTest(slug=slug, status=status), self.assertRaises(ValueError):
                    self.run_case(slug, status=status)
                self.assertEqual(self.connect.call_count, 1)
                self.connect.reset_mock()
            with self.assertRaises(ValueError):
                self.run_case(slug, raw=b'{"error":true,"error":false}')
            self.connect.reset_mock()
        self.assertFalse(list(self.folder.iterdir()))

    def test_secret_echo_and_malformed_second_record_never_publish(self):
        data = self.cases["habitify"]["replies"][0][2]["data"]
        for extra in (dict(data[0], id="another", name=self.token), dict(data[0]),
                      dict(data[0], id="another", status="unknown"),
                      dict(data[0], id="another", progress=dict(data[0]["progress"], current=float("inf")))):
            data[1:] = [extra]
            with self.assertRaises(ValueError):
                self.run_case("habitify")
            self.assertFalse(list(self.folder.iterdir()))
        data.clear()
        self.assertEqual(self.run_case("habitify"), [])


if __name__ == "__main__":
    unittest.main()
