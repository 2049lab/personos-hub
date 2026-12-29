"""Exercise owner checks, response bounds and saved fields without live services."""
from __future__ import annotations

from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "shared/leisure"), str(ROOT / "shared/snapshots")]
import cases_leisure
import leisure
import publish


TOKEN = "example-secret-98251"


class Reply(io.BytesIO):
    status = 200

    @property
    def length(self):
        return len(self.getbuffer()) - self.tell()


class LeisureTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()
        self.cases = cases_leisure.cases()

    def run_case(self, slug, *, status=200, token=TOKEN):
        replies = self.cases[slug]["replies"]
        transport = []
        for _, _, item in replies:
            transport.append(Reply(item if isinstance(item, bytes) else json.dumps(item).encode()))
        transport[-1].status = status
        with patch.object(leisure, "HTTPSConnection") as connection:
            client = connection.return_value
            client.getresponse.side_effect = transport
            count = leisure.export(slug, self.folder, token)
            self.assertEqual(len(replies), connection.call_count)
            for call, request, reply in zip(connection.call_args_list, client.request.call_args_list, replies):
                host, route, _ = reply
                self.assertEqual(call.args, (host,))
                self.assertGreater(call.kwargs["timeout"], 0)
                self.assertEqual(" ".join(request.args), route)
                headers = request.kwargs["headers"]
                auth = "Token " if slug == "listenbrainz" else "Bearer "
                self.assertEqual(headers["Authorization"], auth + token)
                self.assertIn("2049lab/PersonOS-Hub", headers["User-Agent"])
                expected = "application/x-ndjson" if "/puzzle/" in route else "application/json"
                self.assertEqual(headers["Accept"], expected)
        if not count:
            return []
        raw = (self.folder / (slug + ".posfeed")).read_bytes()
        self.assertNotIn(token.encode(), raw)
        rows = publish.batch(raw)[0]
        self.assertEqual(len(rows), count)
        return rows

    def reply(self, slug, index=-1):
        return self.cases[slug]["replies"][index][2]

    def ndjson(self, *items):
        replies = self.cases["lichess"]["replies"]
        data = b"\r\n\n".join(json.dumps(v).encode() for v in items)
        replies[-1] = (*replies[-1][:2], data + b"\n")

    def test_account_scope_replay_rotation_and_timestamps(self):
        for slug, user in (("listenbrainz", "River Finch"), ("bangumi", "121"), ("lichess", "silverrook")):
            with self.subTest(slug=slug):
                rows = self.run_case(slug)
                self.assertEqual(rows, self.run_case(slug, token="replacement-123"))
                self.assertEqual(rows[0]["source"], slug)
                self.assertEqual(rows[0]["account"], sha256((slug + "/" + user).encode()).hexdigest())
                self.assertEqual(rows[0]["timestamp"], "2026-01-01T00:00:00Z")
                self.assertNotIn(user, rows[0]["text"])

    def test_listens_preserve_repeat_plays_without_device_details(self):
        tracks = self.reply("listenbrainz")["payload"]["listens"]
        tracks[0]["track_metadata"]["additional_info"] = {"device": "do-not-store"}
        tracks[0].pop("recording_msid")
        tracks.append(dict(tracks[0], listened_at=1767225400))
        rows = self.run_case("listenbrainz")
        self.assertNotEqual(rows[0]["id"], rows[1]["id"])
        self.assertIn("Garden Suite", rows[0]["text"])
        self.assertNotIn("do-not-store", str(rows))

    def test_listen_identity_failure(self):
        self.reply("listenbrainz", 0)["valid"] = False
        with self.assertRaises(ValueError):
            self.run_case("listenbrainz")
        self.reply("listenbrainz", 0)["valid"] = True
        self.reply("listenbrainz")["payload"]["listens"][0]["user_name"] = "Not the same owner"
        with self.assertRaises(ValueError):
            self.run_case("listenbrainz")
        self.assertFalse(list(self.folder.iterdir()))

    def test_bangumi_private_unavailable_and_edit(self):
        data = self.reply("bangumi")["data"]
        data[0].update(tags=["omit"], comment="omit")
        data.extend([dict(data[0], private=True), dict(data[0], subject=None)])
        first, = self.run_case("bangumi")
        self.assertNotIn("omit", str(first))
        data[0].update(ep_status=8, rate=0)
        latest, = self.run_case("bangumi")
        self.assertEqual(first["id"], latest["id"])
        self.assertIn("chapters: 8", latest["text"])
        self.assertNotIn("rating:", latest["text"])
        data[0]["subject"]["id"] += 1
        with self.assertRaises(ValueError):
            self.run_case("bangumi")

    def test_puzzle_ndjson_milliseconds_and_redaction(self):
        puzzle = self.reply("lichess")
        puzzle["puzzle"].update(solution=["skip"], fen="skip", lastMove="skip")
        self.ndjson(puzzle, dict(puzzle, date=puzzle["date"] - 1, win=False))
        first, second = self.run_case("lichess")
        self.assertNotEqual(first["id"], second["id"])
        self.assertIn("Missed", second["text"])
        self.assertNotIn("skip", str((first, second)))
        self.assertEqual(first["timestamp"], second["timestamp"])

    def test_no_partial_output_for_duplicate_broken_or_excess_ndjson(self):
        puzzle = self.reply("lichess")
        for collection in ([puzzle, puzzle], [puzzle, dict(puzzle, win=1)], [puzzle] * 51):
            self.ndjson(*collection)
            with self.assertRaises(ValueError):
                self.run_case("lichess")
            self.assertFalse(list(self.folder.iterdir()))

    def test_empty_windows(self):
        self.ndjson()
        self.reply("listenbrainz")["payload"].update(count=0, listens=[])
        self.reply("bangumi")["data"][0]["private"] = True
        for slug in self.cases:
            self.assertEqual(self.run_case(slug), [])
        self.assertFalse(list(self.folder.iterdir()))

    def test_decline_redirects_token_leaks_and_unsafe_user_paths(self):
        for slug in self.cases:
            with self.subTest(slug=slug), self.assertRaises(ValueError):
                self.run_case(slug, status=302)
        self.reply("bangumi", 0)["username"] = "../other"
        with self.assertRaises(ValueError):
            self.run_case("bangumi")
        self.reply("listenbrainz")["payload"]["listens"][0]["track_metadata"]["track_name"] = TOKEN
        with self.assertRaises(ValueError):
            self.run_case("listenbrainz")
        with patch.object(leisure, "HTTPSConnection") as connection:
            with self.assertRaises(ValueError):
                leisure.export("lichess", self.folder, "invalid\nheader")
            connection.assert_not_called()
        self.assertFalse(list(self.folder.iterdir()))


if __name__ == "__main__":
    unittest.main()
