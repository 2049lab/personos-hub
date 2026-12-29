"""Replay the four scheduled packages offline with a fake HTTPS transport and host pipe."""
from __future__ import annotations

from contextlib import closing
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent / "directmedia")]
import directmedia
import publish


SLACK = dict(id="slack-live", token="xoxp-synthetic-only", channel="C123")
MEMBER = dict(ok=True, team_id="T321", user_id="U123")
ROOM = dict(id="C123", is_channel=True, name="herbs", is_member=True)
NOTE = dict(type="message", ts="1704067200.123456", text="Sow mint", user="U321")
DISCORD = dict(id="discord-live", token="synthetic.bot.token", channel="123")
BOT = dict(id="101", bot=True)
GUILD = dict(id="123", type=0, guild_id="321", name="garden")
MESSAGE = dict(id="41", type=19, channel_id="123", content="Water", author={"username": "Willow"},
               timestamp="2024-01-01T01:00:00.333+01:00", attachments=["hidden"])
OAUTH = dict(clientID="client-public", clientSecret="synthetic-secret", refreshToken="synthetic-refresh")
DROPBOX = dict(id="dropbox-live", **OAUTH)
BOX = dict(id="box-live", **OAUTH)
ACCESS = dict(access_token="temporary-synthetic-access", token_type="bearer")
ROTATE = dict(refresh_token="replacement-synthetic-refresh", **ACCESS)
SECRETS = (SLACK["token"], DISCORD["token"], *OAUTH.values(), ROTATE["access_token"], ROTATE["refresh_token"])
ACCOUNT = dict(account_id="dbid:123", email="hidden")
FILE = {".tag": "file", "name": "Notes.txt", "id": "id:abc", "path_lower": "hidden",
        "server_modified": "2024-01-01T00:00:00Z", "client_modified": "hidden"}
RECENT = dict(type="recent_item", interaction_type="item_preview", interacted_at="2023-12-31T17:00:00-07:00",
              item={"type": "file", "name": "Notes.txt", "id": "313"}, interaction_shared_link="hidden")


class TestDirectMedia(unittest.TestCase):
    def setUp(self):
        self.directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.events = []
        self.replies = []
        fake = self.enterContext(patch.object(directmedia, "HTTPSConnection"))
        fake.side_effect = self.connect

    def connect(self, host, timeout):
        self.assertGreater(timeout, 0)
        test = self

        class Connection:
            def request(self, method, target, body, headers):
                for token in SECRETS:
                    test.assertNotIn(token, target)
                url = urlsplit(target)
                if body is not None:
                    if headers["Content-Type"] == "application/json":
                        body = json.loads(body)
                    else:
                        test.assertEqual(headers["Content-Type"], "application/x-www-form-urlencoded")
                        body = parse_qs(body.decode())
                test.events.append((host, method, url.path, parse_qs(url.query), body, headers))

            def getresponse(self):
                item = test.replies.pop(0)
                if isinstance(item, Exception):
                    raise item
                self.status = item if type(item) is int else 200
                self.length = 0
                self.body = item if type(item) is bytes else json.dumps(item).encode()
                return closing(self)

            def read(self, limit):
                return self.body[:limit]

            def close(self):
                pass

        return Connection()

    def export(self, job, *responses):
        self.replies = list(responses)
        self.events.clear()
        count = directmedia.export(dict(job, output=str(self.directory)), self.events.append)
        self.assertFalse(self.replies)
        if not count:
            return []
        destination = self.directory / (job["id"] + ".posfeed")
        data = destination.read_bytes()
        rows, (source, owner) = publish.batch(data)
        self.assertEqual(source, job["id"])
        self.assertRegex(owner, "^[0-9a-f]{64}$")
        self.assertEqual(len(rows), count)
        self.assertEqual(destination.stat().st_mode & 0o777, 0o600)
        for token in ("hidden", *SECRETS):
            self.assertNotIn(token.encode(), data)
        return rows

    def test_slack_replay_edit_and_membership(self):
        room = dict(ok=True, channel=ROOM)
        records = [NOTE, dict(NOTE, bot_id="B1"), dict(NOTE, hidden=True), dict(NOTE, subtype="message_deleted")]
        first, = self.export(SLACK, MEMBER, room, dict(ok=True, messages=records))
        self.assertEqual(first["id"], "C123/1704067200.123456")
        self.assertEqual(first["timestamp"], "2024-01-01T00:00:00Z")
        self.assertEqual(self.events[0][:3], ("slack.com", "POST", "/api/auth.test"))
        self.assertEqual(self.events[2][2:4], ("/api/conversations.history", {"channel": ["C123"], "limit": ["15"]}))
        self.assertEqual(self.events[2][-1]["Authorization"], "Bearer " + SLACK["token"])
        next_row, = self.export(SLACK, MEMBER, room, dict(ok=True, messages=[dict(NOTE, text="Water mint")]))
        self.assertEqual(first["id"], next_row["id"])
        self.assertNotEqual(first["text"], next_row["text"])
        for change in [{"id": "C12"}, {"is_mpim": True}, {"is_im": True}, {"is_member": False}]:
            with self.assertRaises(ValueError):
                self.export(SLACK, MEMBER, dict(ok=True, channel=ROOM | change))
            self.assertEqual(len(self.events), 2)
        with self.assertRaises(ValueError):
            self.export(SLACK, dict(ok=False, error="invalid_auth"))

    def test_discord_bot_only_one_guild_channel(self):
        records = [MESSAGE, dict(MESSAGE, author=dict(bot=True)), dict(MESSAGE, content=""), dict(MESSAGE, type=2)]
        row, = self.export(DISCORD, BOT, GUILD, records)
        self.assertEqual(row["text"], "Willow: Water")
        self.assertEqual(row["timestamp"], "2024-01-01T00:00:00Z")
        self.assertEqual(self.events[2][:4], ("discord.com", "GET", "/api/v10/channels/123/messages", {"limit": ["100"]}))
        self.assertTrue(all(event[-1]["Authorization"] == "Bot " + DISCORD["token"] for event in self.events))
        for responses in [({"bot": False},), (BOT, dict(GUILD, type=1)), (BOT, dict(GUILD, id="999")),
                          (BOT, GUILD, [dict(MESSAGE, channel_id="456")])]:
            with self.assertRaises(ValueError):
                self.export(DISCORD, *responses)

    def test_dropbox_root_continuation_and_replay(self):
        page = dict(entries=[{".tag": "folder", "name": "hidden"}], has_more=True, cursor="secret-cursor")
        end = dict(entries=[FILE], has_more=False)
        first, = self.export(DROPBOX, ACCESS, ACCOUNT, page, end)
        self.assertEqual(self.events[0][:3], ("api.dropboxapi.com", "POST", "/oauth2/token"))
        self.assertEqual(self.events[0][4], dict(grant_type=["refresh_token"], client_id=[OAUTH["clientID"]],
                                                client_secret=[OAUTH["clientSecret"]], refresh_token=[OAUTH["refreshToken"]]))
        self.assertNotIn("Authorization", self.events[0][-1])
        self.assertEqual(self.events[2][4], dict(path="", recursive=False, include_deleted=False, limit=500))
        self.assertEqual(self.events[3][2], "/2/files/list_folder/continue")
        self.assertEqual(self.events[3][4], dict(cursor="secret-cursor"))
        self.assertEqual(first["title"], "Notes.txt")
        self.assertEqual(first["timestamp"], "2024-01-01T00:00:00Z")
        self.assertEqual([first], self.export(DROPBOX, ROTATE, ACCOUNT, end))
        self.assertEqual(self.events[1], ROTATE["refresh_token"])
        with self.assertRaises(ValueError):
            self.export(DROPBOX, ACCESS, ACCOUNT, page, page)

    def test_box_rotates_before_first_read_and_after_downstream_failure(self):
        user = dict(id="101", login="hidden")
        recent = dict(entries=[RECENT, dict(RECENT, item=None)])
        row, = self.export(BOX, ROTATE, user, recent)
        self.assertEqual(row["timestamp"], "2024-01-01T00:00:00Z")
        self.assertEqual(row["text"], "Previewed Notes.txt")
        self.assertEqual(self.events[0][:3], ("api.box.com", "POST", "/oauth2/token"))
        self.assertEqual(self.events[1], ROTATE["refresh_token"])
        self.assertEqual(self.events[2][2], "/2.0/users/me")
        self.assertEqual(self.events[3][2:4], ("/2.0/recent_items", {"limit": ["100"]}))
        self.assertEqual(self.events[3][-1]["Authorization"], "Bearer " + ACCESS["access_token"])
        with self.assertRaises(TimeoutError):
            self.export(BOX, ROTATE, TimeoutError())
        self.assertEqual(self.events[1], ROTATE["refresh_token"])
        for reply in (ACCESS, dict(ROTATE, refresh_token=BOX["refreshToken"]), dict(ROTATE, refresh_token="x\ny")):
            with self.assertRaises(ValueError):
                self.export(BOX, reply)
            self.assertEqual(len(self.events), 1)

    def test_rejected_inputs_never_reach_network(self):
        for job in (dict(SLACK, token="xoxp-no\r\nheader"), dict(SLACK, channel="D123"),
                    dict(DISCORD, channel="../users"), dict(DISCORD, token="Bot test"),
                    dict(BOX, clientID=""), dict(BOX, refreshToken="invalid\n"), dict(BOX, id="other")):
            with self.assertRaises((KeyError, ValueError)):
                self.export(job)
            self.assertFalse(self.events)

    def test_unsafe_or_incomplete_results_do_not_replace_previous_snapshot(self):
        self.export(DISCORD, BOT, GUILD, [MESSAGE])
        path = self.directory / "discord-live.posfeed"
        before = path.read_bytes()
        for response in (302, 401, 403, 429, 503, [MESSAGE, MESSAGE], [MESSAGE] * 101,
                         [dict(MESSAGE, content=DISCORD["token"])], b'{"id":"a","id":"b"}',
                         [dict(MESSAGE, timestamp="2024-01-01")], b"x" * (publish.MAX_BYTES + 1)):
            with self.assertRaises(ValueError):
                self.export(DISCORD, BOT, GUILD, response)
            self.assertEqual(len(self.events), 3)
        self.assertFalse(self.export(DISCORD, BOT, GUILD, []))
        with self.assertRaises(ValueError):
            self.export(DISCORD, dict(BOT, id="201"), GUILD, [MESSAGE])
        self.assertEqual(before, path.read_bytes())

    def test_oauth_echo_never_published(self):
        for token in (*OAUTH.values(), ROTATE["access_token"], ROTATE["refresh_token"]):
            with self.assertRaises(ValueError):
                self.export(BOX, ROTATE, {"id": "42"}, dict(entries=[dict(RECENT, item=dict(RECENT["item"], name=token))]))
        self.assertFalse(list(self.directory.iterdir()))

    def test_flat_workers_private_pipe_and_redacted_failure(self):
        program = """
import json,runpy,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import directmedia
replies = iter(json.loads(sys.argv[2]))
directmedia.HTTPSConnection = lambda *a, **kw: sys.exit(98)
directmedia.API.request = lambda *a, **kw: next(replies)
runpy.run_path(str(Path(sys.argv[1])/'collect.py'), run_name='__main__')
"""
        cases = [(SLACK, [MEMBER, dict(ok=True, channel=ROOM), dict(ok=True, messages=[NOTE])]),
                 (DISCORD, [BOT, GUILD, [MESSAGE]]),
                 (DROPBOX, [ACCESS, ACCOUNT, dict(entries=[FILE], has_more=False)]),
                 (BOX, [ROTATE, {"id": "101"}, dict(entries=[RECENT])]), (BOX, [ROTATE])]
        for index, (job, replies) in enumerate(cases):
            folder = self.directory / str(index)
            output = folder / "out"
            output.mkdir(parents=True)
            manifest = ROOT / "connectors" / job["id"] / "connector.json"
            for relative, digest in json.loads(manifest.read_bytes())["runtime"]["files"].items():
                data = (ROOT / relative).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), digest)
                (folder / Path(relative).name).write_bytes(data)
            result = subprocess.run([sys.executable, "-IB", "-c", program, folder, json.dumps(replies)],
                                    cwd="/", env={}, input=json.dumps(dict(job, output=str(output))).encode(),
                                    capture_output=True, timeout=10)
            expected = b'{"refreshToken":"replacement-synthetic-refresh"}\n' if job is BOX else b""
            self.assertEqual(result.stdout, expected)
            if len(replies) == 1:
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stderr, b"The scheduled collection did not complete.\n")
                self.assertFalse(list(output.iterdir()))
            else:
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse(result.stderr)
                self.assertTrue((output / (job["id"] + ".posfeed")).is_file())


if __name__ == "__main__":
    unittest.main()
