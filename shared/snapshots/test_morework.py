"""Rehearse token rotation, task ownership and meeting scope without network access."""
import base64
from datetime import datetime, timedelta, timezone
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
sys.path[:0] = [str(HERE), str(HERE.parent / "morework")]
import morework
import publish


GRANT = dict(clientID="mock-client-id", clientSecret="mock-client-secret", refreshToken="mock-previous-refresh")
ACCESS = "mock-access-token"
NEW = "mock-next-refresh"
AUTH = dict(token_type="Bearer", access_token=ACCESS, refresh_token=NEW)
SECRETS = [*GRANT.values(), ACCESS, NEW]
USER = dict(id="my-user", emails=["hidden@example.invalid"])
TIME = datetime.now(timezone.utc).replace(microsecond=0)
START = (TIME - timedelta(hours=3)).isoformat()
END = (TIME - timedelta(hours=2)).isoformat()
ZOOM = dict(id=77, uuid="/test+uuid=", host_id="my-user", topic="Workshop", start_time=START, duration=60,
            type=8, agenda="hidden", join_url="hidden")
WEBEX = dict(id="call-1", title="Sales", hostEmail=USER["emails"][0], hostKey="hidden", start=START, end=END,
             meetingType="meeting", state="ended")
PERSON = dict(uuid="{6c620a07-3b54-477d-b112-9f996901d448}")
REPO = dict(uuid="{99eb4518-b9b1-4637-a3ee-c023faf169f6}")
PR = dict(id=2, author=PERSON, destination=dict(repository=REPO), title="Fix", state="OPEN", updated_on=START,
          description="hidden")
DART = dict(id="my-user", name="hidden", email=USER["emails"][0])
TASK = dict(id="assignment", title="Review", dartboard="Release", status="Ready", updatedAt=START,
            assignees=["other", "hidden"], description="hidden")
TODO = dict(id=10, owner=USER, description="Test", status="OPEN", updatedAt=START, party="hidden")


class TestMoreWork(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.calls, self.returned = [], []
        self.enterContext(patch.object(morework, "HTTPSConnection", side_effect=self.connect))

    def connect(self, host, timeout):
        self.assertGreater(timeout, 0)
        test = self

        class Connection:
            def request(self, method, path, headers, body):
                test.assertTrue(all(v not in path for v in SECRETS))
                if method == "POST":
                    test.assertIn((host, path), morework.OAUTH.values())
                    test.assertEqual(headers["Content-Type"], "application/x-www-form-urlencoded")
                else:
                    test.assertEqual(method, "GET")
                    test.assertIsNone(body)
                    test.assertEqual(headers["Authorization"], "Bearer " + ACCESS)
                url = urlsplit(path)
                params = parse_qs(body.decode() if body else url.query)
                test.calls.append((host, url.path, params, headers, test.returned.copy()))

            def getresponse(self):
                reply = test.queue.pop(0)
                if isinstance(reply, Exception):
                    raise reply
                self.status = reply if type(reply) is int else 200
                self.length = 0
                self.payload = reply if isinstance(reply, bytes) else json.dumps(reply).encode()
                return self

            def read(self, size):
                return self.payload[:size]

            def __enter__(self):
                return self

            def __exit__(self, *args):
                pass

            def close(self):
                pass

        return Connection()

    def collect(self, slug, *replies, **extra):
        self.calls, self.returned = [], []
        self.queue = list(replies)
        grant = GRANT if slug in morework.OAUTH else {"token": ACCESS}
        job = dict(id=slug, output=str(self.folder), resource="group/repo") | grant | extra
        count = morework.export(job, self.returned.append)
        self.assertEqual(self.queue, [])
        if not count:
            return []
        path = self.folder / (slug + ".posfeed")
        data = path.read_bytes()
        for value in SECRETS + ["hidden"]:
            self.assertNotIn(value.encode(), data)
        rows, (source, owner) = publish.batch(data)
        self.assertRegex(owner, "^[0-9a-f]{64}$")
        self.assertEqual(source, slug)
        self.assertEqual(len(rows), count)
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        return rows

    def test_zoom_auth_occurrences_and_dates(self):
        other = dict(ZOOM, uuid="second-instance", start_time=END)
        old = dict(ZOOM, start_time=(TIME - timedelta(days=9)).isoformat())
        rows = self.collect("zoom", AUTH, USER, dict(meetings=[ZOOM, other, old, dict(ZOOM, type=3)]))
        self.assertEqual([v["id"] for v in rows], [ZOOM["uuid"], other["uuid"]])
        self.assertEqual(self.calls[0][:2], ("zoom.us", "/oauth/token"))
        self.assertEqual(self.calls[0][2], {"grant_type": ["refresh_token"], "refresh_token": [GRANT["refreshToken"]]})
        auth = base64.b64encode((GRANT["clientID"] + ":" + GRANT["clientSecret"]).encode()).decode()
        self.assertEqual(self.calls[0][3]["Authorization"], "Basic " + auth)
        self.assertEqual(self.calls[1][4], [NEW])
        self.assertEqual(self.calls[2][:2], ("api.zoom.us", "/v2/users/me/meetings"))
        self.assertEqual(self.calls[2][2]["type"], ["previous_meetings"])
        with self.assertRaises(ValueError):
            self.collect("zoom", AUTH, USER, dict(meetings=[dict(ZOOM, host_id="other")]))

    def test_webex_host_and_ended(self):
        reply = dict(items=[WEBEX, dict(WEBEX, state="lobby"), dict(WEBEX, meetingType="scheduledMeeting"),
                            dict(WEBEX, hostEmail="other@example.invalid")])
        row, = self.collect("webex", AUTH, USER, reply)
        self.assertEqual(row["timestamp"], START.replace("+00:00", "Z"))
        self.assertEqual(self.calls[0][:2], ("webexapis.com", "/v1/access_token"))
        self.assertEqual(self.calls[0][2]["client_secret"], [GRANT["clientSecret"]])
        self.assertNotIn("Authorization", self.calls[0][3])
        self.assertEqual(self.calls[2][2]["meetingType"], ["meeting"])
        self.assertEqual(self.returned, [NEW])

    def test_rotation_precedes_failed_read_and_keeps_feed(self):
        self.collect("zoom", AUTH, USER, dict(meetings=[ZOOM]))
        path = self.folder / "zoom.posfeed"
        first = path.read_bytes()
        for problem in [302, 401, 429, TimeoutError(), b'{"id":"one","id":"two"}']:
            with self.assertRaises((ValueError, TimeoutError)):
                self.collect("zoom", AUTH, problem)
            self.assertEqual(self.returned, [NEW])
            self.assertEqual(len(self.calls), 2)
        for secret in SECRETS:
            with self.assertRaises(ValueError):
                self.collect("zoom", AUTH, USER, dict(meetings=[dict(ZOOM, topic=secret)]))
        self.assertFalse(self.collect("zoom", AUTH, USER, dict(meetings=[])))
        self.assertEqual(path.read_bytes(), first)

    def test_bad_grants_and_redirects(self):
        for response in [302, 401, 429, dict(AUTH, refresh_token=ACCESS), dict(AUTH, refresh_token="bad\nsecret")]:
            with self.assertRaises(ValueError):
                self.collect("webex", response)
            self.assertFalse(self.returned)
            self.assertEqual(len(self.calls), 1)
        with self.assertRaises(ValueError):
            self.collect("zoom", refreshToken="bad\r\nheader")
        self.assertFalse(self.calls)

    def test_bitbucket_authorship_and_replay(self):
        first, = self.collect("bitbucket", PERSON, dict(values=[PR]))
        self.assertEqual(self.calls[1][1], "/2.0/repositories/group/repo/pullrequests")
        self.assertEqual(self.calls[1][2]["q"], ['author.uuid="' + PERSON["uuid"] + '"'])
        self.assertEqual(self.calls[1][2]["state"], ["OPEN", "MERGED", "DECLINED"])
        revised, = self.collect("bitbucket", PERSON, dict(values=[dict(PR, state="MERGED")]))
        self.assertEqual(first["id"], revised["id"])
        self.assertNotEqual(first["text"], revised["text"])
        with self.assertRaises(ValueError):
            self.collect("bitbucket", PERSON, dict(values=[dict(PR, author=REPO)]))
        for scope in ("../other", "https://example.invalid", "test/repo?key", "test/.."):
            with self.assertRaises(ValueError):
                self.collect("bitbucket", resource=scope)
            self.assertFalse(self.calls)

    def test_dart_name_or_email_and_server_filter(self):
        single = dict(TASK, id="two", assignee=DART["email"], assignees=None)
        rows = self.collect("dart", DART, dict(results=[TASK, single, dict(TASK, assignees=["other"])]))
        self.assertEqual(len(rows), 2)
        self.assertEqual(self.calls[-1][2]["assignee_id"], [DART["id"]])
        self.assertFalse(self.returned)

    def test_capsule_no_unassigned_closed_or_co_workers(self):
        page = dict(tasks=[TODO, dict(TODO, owner=None), dict(TODO, owner={"id": 23}), dict(TODO, status="COMPLETED")])
        row, = self.collect("capsulecrm", {"user": USER}, page)
        self.assertEqual(row["id"], "10")
        self.assertEqual(self.calls[1][2]["status"], ["open"])
        self.assertFalse(self.returned)

    def test_flattened_cli_return_channel_and_late_failure(self):
        for slug in morework.HOSTS:
            spec = json.loads((ROOT / "connectors" / slug / "connector.json").read_bytes())
            if "shared/morework/collect.py" not in spec["runtime"]["files"]:
                continue
            for relative, expected in spec["runtime"]["files"].items():
                payload = (ROOT / relative).read_bytes()
                self.assertEqual(hashlib.sha256(payload).hexdigest(), expected)
                (self.folder / Path(relative).name).write_bytes(payload)
        program = """
import json, runpy, sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import morework
replies = iter(json.loads(sys.argv[2]))
morework.HTTPSConnection = lambda *a,**kw: sys.exit(99)
morework.request = lambda *a,**kw: next(replies)
runpy.run_path(str(Path(sys.argv[1]) / 'collect.py'), run_name='__main__')
"""
        job = dict(id="zoom", output=str(self.folder), **GRANT)
        for code, replies in [(1, [AUTH]), (0, [AUTH, USER, dict(meetings=[ZOOM])])]:
            result = subprocess.run([sys.executable, "-IB", "-c", program, self.folder, json.dumps(replies)],
                                    input=json.dumps(job).encode(), env={}, cwd="/", capture_output=True, timeout=10)
            self.assertEqual(result.returncode, code, result.stderr)
            self.assertEqual(result.stdout, ('{"refreshToken":"' + NEW + '"}\n').encode())
            for secret in SECRETS:
                self.assertNotIn(secret.encode(), result.stderr)


if __name__ == "__main__":
    unittest.main()
