"""Synthetic responses only. No gws installation, network or credentials needed."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import google as feed


ADDRESS = "demo@example.invalid"
MAIL = {"emailAddress": ADDRESS}
CALENDAR = {"primary": True, "id": ADDRESS}


def metadata(identifier):
    return dict(id=identifier, labelIds=["INBOX"], internalDate="1704067200123", snippet="private",
                payload=dict(body={"data": "private"}, headers=[
                    {"name": "SUBJECT", "value": "Hello\nworld"}, {"name": "From", "value": "Sender"}]))


class ExportTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "private export"
        self.output = self.folder / "gmail.posfeed"
        self.calls = []
        self.replies = []
        stub = patch.object(subprocess, "run", side_effect=self.fake)
        stub.start()
        self.addCleanup(stub.stop)

    def fake(self, args, **options):
        self.assertEqual(args[0], "gws")
        self.assertEqual(args[-4:-1], ["--format", "json", "--params"])
        self.assertEqual(options["stdin"], subprocess.DEVNULL)
        self.assertGreater(options["timeout"], 0)
        self.assertFalse(options.get("shell"))
        self.calls.append((" ".join(args[1:-4]), json.loads(args[-1])))
        reply = self.replies.pop(0)
        if callable(reply):
            reply = reply()
        if isinstance(reply, Exception):
            raise reply
        return subprocess.CompletedProcess(args, 0, json.dumps(reply).encode())

    def grant(self, scope="gmail"):
        self.replies.append(MAIL if scope == "gmail" else CALENDAR)
        feed.authorize(self.folder, scope, ADDRESS.upper())

    def test_inbox_pages_headers_and_bound(self):
        self.grant()
        self.assertFalse(self.output.exists())
        self.replies = [MAIL, dict(messages=[{"id": "a"}], nextPageToken="second"), metadata("a"),
                        dict(messages=[{"id": "b"}], nextPageToken="more"), metadata("b"), MAIL]
        self.assertEqual(feed.export(self.folder, "gmail", 2), (2, True))
        rows = json.loads(self.output.read_bytes())
        self.assertEqual(set(rows[0]), {"id", "account", "timestamp", "source", "text", "title"})
        self.assertTrue(all(isinstance(v, str) and v for row in rows for v in row.values()))
        self.assertEqual(rows[0]["timestamp"], "2024-01-01T00:00:00+00:00")
        self.assertEqual(rows[1]["title"], "Hello world")
        self.assertEqual(rows[1]["text"], "From: Sender")
        self.assertNotIn("private", self.output.read_text())
        self.assertNotIn(ADDRESS, self.output.read_text() + (self.folder / feed.STATE).read_text())
        self.assertEqual(self.output.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.calls[4][1]["pageToken"], "second")
        self.assertEqual(self.calls[4][1]["maxResults"], 1)
        for cmd, params in self.calls:
            if cmd == "gmail users messages list":
                self.assertEqual(params["labelIds"], ["INBOX"])
                self.assertFalse(params["includeSpamTrash"])
            elif cmd == "gmail users messages get":
                self.assertEqual(params["userId"], ADDRESS)
                self.assertEqual(params["format"], "metadata")
                self.assertEqual(params["metadataHeaders"], ["Subject", "From"])
                self.assertNotRegex(params["fields"], "body|snippet|parts|raw")
            else:
                self.assertEqual(cmd, "gmail users getProfile")

    def test_primary_calendar_dates_and_pagination(self):
        self.grant("calendar")
        first = dict(id="a", status="confirmed", start={"date": "2025-07-01"}, summary="見" * 400)
        second = dict(id="b", status="tentative", start={"dateTime": "2025-07-01T13:45:00.2+09:00"})
        self.replies = [CALENDAR, dict(timeZone="Asia/Tokyo", items=[first], nextPageToken="p"),
                        dict(items=[second, dict(id="c", status="cancelled")]), CALENDAR]
        self.assertEqual(feed.export(self.folder, "calendar", 50), (2, False))
        a, b = json.loads((self.folder / "calendar.posfeed").read_bytes())
        self.assertLess(len(a["title"].encode()), 512)
        self.assertEqual(a["timestamp"], "2025-06-30T15:00:00+00:00")
        self.assertEqual(b["timestamp"], "2025-07-01T04:45:00+00:00")
        self.assertFalse(self.output.exists())
        for command, params in self.calls:
            if command == "calendar calendarList get":
                self.assertEqual(params["calendarId"], "primary")
            else:
                self.assertEqual(command, "calendar events list")
                self.assertEqual(params["calendarId"], ADDRESS)
                self.assertNotRegex(params["fields"], "attendees|description|location|attachments")
        self.replies = [dict(CALENDAR, primary=False)]
        with self.assertRaises(feed.ExportError):
            feed.export(self.folder, "calendar", 50)

    def test_changed_account_never_overwrites_previous_folder(self):
        other = {"emailAddress": "other@example.invalid"}
        self.grant()
        self.output.write_bytes(b"previous")
        for replies in ([other], [MAIL, {"resultSizeEstimate": 0}, other]):
            self.replies = replies
            with self.assertRaises(feed.ExportError):
                feed.export(self.folder, "gmail", 20)
        feed.authorize(self.folder, "gmail", None)
        self.replies = [other, other]
        with self.assertRaises(feed.ExportError):
            feed.authorize(self.folder, "gmail", other["emailAddress"])
        separate = self.folder.parent / "other"
        feed.authorize(separate, "gmail", other["emailAddress"])
        self.assertNotEqual(feed.grants(self.folder)["account"], feed.grants(separate)["account"])
        self.assertEqual(self.output.read_bytes(), b"previous")

    def test_withdrawal_during_final_check_and_future_runs(self):
        self.grant()
        self.grant("calendar")
        self.output.write_bytes(b"previous")

        def revoke():
            feed.authorize(self.folder, "gmail", None)
            return MAIL

        self.replies = [MAIL, {"resultSizeEstimate": 0}, revoke]
        for _ in range(2):
            with self.assertRaises(feed.ExportError):
                feed.export(self.folder, "gmail", 10)
        self.assertEqual(self.output.read_bytes(), b"previous")
        self.assertEqual(len(self.calls), 5)
        self.assertIn("calendar", feed.grants(self.folder))

    def test_errors_limits_and_duplicate_pages_preserve_old_snapshot(self):
        self.grant()
        self.output.write_bytes(b"previous")
        page = dict(messages=[], nextPageToken="loop")
        for replies in ([MAIL, page, page], [MAIL, {}], [MAIL, {"error": "private"}],
                        [MAIL, {"messages": [{"id": "a"}]}, metadata("b")],
                        [MAIL, {"messages": [{"id": "a"}, {"id": "a"}]}, metadata("a")],
                        [MAIL, subprocess.TimeoutExpired("gws", 30)]):
            self.replies = replies
            with self.assertRaises((feed.ExportError, subprocess.TimeoutExpired)):
                feed.export(self.folder, "gmail", 10)
            self.assertEqual(self.output.read_bytes(), b"previous")
        for limit in (0, 2001):
            with self.assertRaises(feed.ExportError):
                feed.export(self.folder, "gmail", limit)
        with patch.object(feed, "MAX_BYTES", 10), self.assertRaises(feed.ExportError):
            feed.replace(self.output, ["x" * 10])
        self.assertEqual(self.output.read_bytes(), b"previous")

    def test_replay_and_out_of_inbox(self):
        self.grant()
        page = dict(messages=[{"id": "a"}, {"id": "b"}])
        self.replies = [MAIL, page, metadata("a"), dict(metadata("b"), labelIds=["SENT"]), MAIL] * 2
        self.assertEqual(feed.export(self.folder, "gmail", 10), (1, False))
        first = self.output.read_bytes()
        self.assertEqual(feed.export(self.folder, "gmail", 10), (1, False))
        self.assertEqual(first, self.output.read_bytes())


if __name__ == "__main__":
    unittest.main()
