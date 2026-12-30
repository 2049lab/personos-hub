"""Exercise the installed Calendar package with synthetic, paginated gws responses."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_worker_contract import stage

ADDRESS = "garden@example.invalid"
STAMP = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(timespec="seconds")


def events(start, count, token=None):
    page = dict(items=[
        dict(id=str(i), status="confirmed", summary=f"Plant {i}", start=dict(dateTime=STAMP))
        for i in range(start, start + count)
    ])
    if token:
        page["nextPageToken"] = token
    return page


class CalendarTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        stage(root, "googlecalendar", {})
        self.folder = root / "output"
        self.folder.mkdir()
        self.feed = self.folder / "calendar.posfeed"
        self.calls = []
        self.enterContext(patch.object(sys, "path", sys.path.copy()))
        self.enterContext(patch.dict(sys.modules))
        sys.modules.pop("google", None)
        self.worker = runpy.run_path(str(root / "collect.py"))

    def sync(self, *pages, switch=False):
        replies = iter(pages)

        def request(args, **kwargs):
            self.assertEqual(args[0], "gws")
            self.assertEqual(args[-4:-1], ["--format", "json", "--params"])
            self.assertGreater(kwargs["timeout"], 0)
            params = json.loads(args[-1])
            command = " ".join(args[1:-4])
            if command == "calendar calendarList get":
                self.assertEqual(params["calendarId"], "primary")
                address = "other@example.invalid" if switch and self.calls else ADDRESS
                data = dict(primary=True, id=address)
            else:
                self.assertEqual(command, "calendar events list")
                self.calls.append(params)
                data = next(replies)
            return subprocess.CompletedProcess(args, 0, json.dumps(data).encode())

        with patch.object(subprocess, "run", request):
            self.worker["collect"](dict(id="googlecalendar", account=ADDRESS, output=str(self.folder)))
        self.assertIsNone(next(replies, None))

    def test_follow_tokens_through_short_and_empty_pages_with_one_time_window(self):
        self.sync(events(0, 50, "a"), dict(nextPageToken="b"), events(50, 100, "c"), events(150, 3))
        rows = json.loads(self.feed.read_bytes())
        self.assertEqual(len(rows), 153)
        self.assertEqual(rows[-1]["id"], sha256(b"152").hexdigest())
        self.assertEqual(rows[-1]["account"], sha256(("google/" + ADDRESS).encode()).hexdigest())
        self.assertEqual(rows[-1]["source"], "google-calendar")
        self.assertEqual([q.get("pageToken") for q in self.calls], [None, "a", "b", "c"])
        bounds, = {(q["timeMin"], q["timeMax"]) for q in self.calls}
        self.assertEqual(datetime.fromisoformat(bounds[1]) - datetime.fromisoformat(bounds[0]), timedelta(days=14))
        for params in self.calls:
            self.assertEqual(params["calendarId"], ADDRESS)
            self.assertTrue(params["singleEvents"])
            self.assertFalse(params["showDeleted"])
            self.assertNotRegex(params["fields"], "description|attendees|location")

    def test_exact_limit_is_complete_with_no_token(self):
        self.sync(*(events(i * 100, 100, str(i + 1) if i < 19 else None) for i in range(20)))
        self.assertEqual(len(json.loads(self.feed.read_bytes())), 2000)

    def test_empty_calendar_needs_no_feed(self):
        self.sync(dict(timeZone="Asia/Shanghai"))
        self.assertFalse(self.feed.exists())

    def test_incomplete_pages_and_account_switch_preserve_previous_output(self):
        self.feed.write_bytes(b"previous")
        for pages, switch, message in [
            ([events(i * 100, 100, str(i + 1)) for i in range(20)], False, "2,000"),
            ([dict(nextPageToken=str(i)) for i in range(50)], False, "50 pages"),
            ([events(0, 1, "loop"), events(1, 1, "loop")], False, "page token"),
            ([events(0, 1, "next"), dict(error="denied")], False, "Invalid gws response"),
            ([events(0, 1)], True, "account"),
        ]:
            self.calls.clear()
            with self.subTest(reason=message), self.assertRaisesRegex(self.worker["google"].ExportError, message):
                self.sync(*pages, switch=switch)
            self.assertEqual(self.feed.read_bytes(), b"previous")


if __name__ == "__main__":
    unittest.main()
