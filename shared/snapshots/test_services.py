"""Install service workers into a temporary folder and replay synthetic HTTPS responses."""
import base64
import hashlib
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import publish
import services

TOKEN = "synthetic-test-only"
START = (datetime.now(timezone.utc) - timedelta(hours=3)).replace(microsecond=0)
END = START + timedelta(minutes=12)
USER = dict(id=37, email="hidden")
BOOKMARK = dict(_id=7, user={"$id": 37}, link="https://example.invalid/test?q=hidden#hidden",
                created=START.isoformat(), note="Recipes", tags=["garden"], title="Mint")
THREAD = dict(id="thread", updated_at=START.isoformat(), unread=True, reason="mention",
              subject=dict(type="Issue", title="Check draft", url="hidden"), repository=dict(full_name="demo/work"))
SESSION = dict(id=7, user_id=37, start=START.isoformat(), stop=END.isoformat(),
               description="Planning", duration=720, rate="hidden")
ENTRY = dict(id="entry", userId="37", workspaceId="workspace", description="Notes", costRate="hidden",
             timeInterval=dict(start=START.isoformat(), end=END.isoformat()))
HARVEST = dict(user=USER, accounts=[dict(id=17, product="harvest"), dict(id=99, product="forecast")])
WORK = dict(id=4, user=dict(id=99), is_running=False, spent_date=START.date().isoformat(), updated_at=END.isoformat(),
            project=dict(name="Plants"), task=dict(name="Sowing"), hours=0.2, notes="Seeds", hourly_rate="hidden")


class TestServices(unittest.TestCase):
    def setUp(self):
        self.directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.responses = []
        self.calls = []
        connection = self.enterContext(patch.object(services, "HTTPSConnection"))
        connection.side_effect = self.connect

    def connect(self, host, timeout):
        self.assertGreater(timeout, 0)
        test = self

        class Connection:
            def request(self, method, target, headers):
                test.assertEqual(method, "GET")
                test.assertNotIn(TOKEN, target)
                url = urlsplit(target)
                test.calls.append((host, url.path, parse_qs(url.query), headers))

            def getresponse(self):
                item = test.responses.pop(0)
                if isinstance(item, Exception):
                    raise item
                self.status = item if type(item) is int else 200
                self.length = 0
                self.body = json.dumps(item).encode()
                return self

            def read(self, limit):
                return self.body[:limit]

            def __enter__(self):
                return self

            def __exit__(self, *args):
                pass

            def close(self):
                pass

        return Connection()

    def export(self, slug, *responses):
        self.responses = list(responses)
        count = services.export(slug, self.directory, TOKEN)
        self.assertFalse(self.responses)
        if count == 0:
            return []
        path = self.directory / (slug + ".posfeed")
        data = path.read_bytes()
        rows, (service, owner) = publish.batch(data)
        self.assertEqual(service, slug)
        self.assertEqual(count, len(rows))
        self.assertRegex(owner, "^[0-9a-f]{64}$")
        self.assertNotIn(TOKEN.encode(), data)
        self.assertNotIn(b"hidden", data)
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        return rows

    def test_bookmarks_no_shared_items_credentials_or_url_parameters(self):
        result = {"items": [BOOKMARK, BOOKMARK | {"creatorRef": {"_id": 83}},
                            BOOKMARK | {"link": "https://hidden@example.invalid/private"}]}
        row, = self.export("raindrop", {"user": {"_id": 37}}, result)
        self.assertIn("#garden", row["text"])
        self.assertIn("https://example.invalid/test", row["text"])
        self.assertEqual(self.calls[1][1], "/rest/v1/raindrops/0")
        self.assertEqual(self.calls[1][2]["perpage"], ["50"])

    def test_participating_notifications_replayed(self):
        row, = self.export("githubnotifications", USER, [THREAD])
        updated, = self.export("githubnotifications", USER, [THREAD | {"unread": False}])
        self.assertEqual(row["id"], updated["id"])
        self.assertNotEqual(row["text"], updated["text"])
        self.assertEqual(self.calls[1][2]["participating"], ["true"])
        self.assertEqual(self.calls[1][-1]["Authorization"], "Bearer " + TOKEN)

    def test_toggl_time_window_running_and_wrong_user(self):
        data = [SESSION, SESSION | {"stop": None}, SESSION | {"start": (START - timedelta(days=9)).isoformat()}]
        row, = self.export("toggl", USER, data)
        self.assertIn("720 s", row["text"])
        self.assertEqual(self.calls[1][1], "/api/v9/me/time_entries")
        basic = base64.b64encode((TOKEN + ":api_token").encode()).decode()
        self.assertEqual(self.calls[1][-1]["Authorization"], "Basic " + basic)
        with self.assertRaises(services.ServiceError):
            self.export("toggl", USER, [SESSION | {"user_id": 199}])

    def test_clockify_no_other_workspace_or_user(self):
        profile = USER | {"activeWorkspace": "workspace"}
        row, = self.export("clockify", profile, [ENTRY])
        self.assertIn("720 s", row["text"])
        self.assertEqual(self.calls[1][1], "/api/v1/workspaces/workspace/user/37/time-entries")
        self.assertEqual(self.calls[1][-1]["X-Api-Key"], TOKEN)
        for changes in [{"userId": "99"}, {"workspaceId": "wrong"}]:
            with self.assertRaises(services.ServiceError):
                self.export("clockify", profile, [ENTRY | changes])

    def test_harvest_member_and_login_ids_differ(self):
        row, = self.export("harvest", HARVEST, {"id": 99}, {"time_entries": [WORK]})
        self.assertIn("0.2 h", row["text"])
        self.assertEqual(self.calls[0][0], "id.getharvest.com")
        self.assertEqual(self.calls[1][1], "/v2/users/me")
        self.assertEqual(self.calls[2][-1]["Harvest-Account-Id"], "17")
        self.assertEqual(self.calls[2][2]["user_id"], ["99"])
        with self.assertRaises(services.ServiceError):
            self.export("harvest", HARVEST, {"id": 38}, {"time_entries": [WORK]})

    def test_failed_or_empty_run_preserves_snapshot(self):
        self.export("githubnotifications", USER, [THREAD])
        output = self.directory / "githubnotifications.posfeed"
        before = output.read_bytes()
        for user, reply in [(dict(id=4), [THREAD]), (USER, [THREAD, THREAD]), (USER, TimeoutError()),
                            (USER, [THREAD | {"reason": TOKEN}]), (USER, 401), (USER, 302), (USER, 429)]:
            with self.assertRaises((ValueError, TimeoutError)):
                self.export("githubnotifications", user, reply)
            self.assertEqual(before, output.read_bytes())
        self.assertFalse(self.export("githubnotifications", USER, []))
        self.assertEqual(before, output.read_bytes())

    def test_bad_token_no_connection(self):
        with self.assertRaises(services.ServiceError):
            services.export("raindrop", self.directory, "bad\r\nheader")
        self.assertFalse(self.calls)

    def test_flat_cli_without_installed_project(self):
        root = HERE.parents[1]
        manifest = root / "connectors/githubnotifications/connector.json"
        for relative, digest in json.loads(manifest.read_bytes())["runtime"]["files"].items():
            source = root / relative
            data = source.read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest)
            (self.directory / source.name).write_bytes(data)
        program = """
import sys,json,runpy
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import services
data = iter(json.loads(sys.argv[2]))
services.HTTPSConnection = lambda *a,**kw: sys.exit(99)
services.API.get = lambda api, path, **kw: next(data)
runpy.run_path(str(Path(sys.argv[1])/'collect.py'), run_name='__main__')
"""
        job = dict(id="githubnotifications", output=str(self.directory), token=TOKEN)
        result = subprocess.run([sys.executable, "-IB", "-c", program, self.directory, json.dumps([USER, [THREAD]])],
                                cwd="/", env={}, input=json.dumps(job).encode(), capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout + result.stderr, b"")
        path = self.directory / "githubnotifications.posfeed"
        self.assertEqual(json.loads(path.read_bytes())[0]["title"], "Check draft")


if __name__ == "__main__":
    unittest.main()
