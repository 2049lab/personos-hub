"""Exercise the installable work readers offline with synthetic, adversarial HTTPS replies."""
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
sys.path[:0] = [str(HERE), str(HERE.parent / "workaccounts")]
import publish
import workaccounts as work


TOKEN = "synthetic-secret-only"
NOW = datetime.now(timezone.utc).replace(microsecond=0)
START = (NOW - timedelta(hours=3)).isoformat()
END = (NOW - timedelta(hours=2)).isoformat()
STAMP = START.replace("+00:00", "Z")
EMAIL = "me@example.invalid"
MEMBER = "8ea64cf7-3f86-4673-8a8f-00f08f4c1213"
ME = {"id": 72, "name": "hidden"}
CAL_USER = {"resource": {"uri": "https://api.calendly.com/users/test-user"}}
EVENT = dict(uri="https://api.calendly.com/scheduled_events/event", name="Call", status="active",
             start_time=START, end_time=END, event_memberships=[dict(user=CAL_USER["resource"]["uri"])],
             location="hidden", event_guests=["hidden"])
BOOKING = dict(uid="demo-uid", hosts=[ME], title="Standup", status="accepted", start=START, end=END,
               attendees=["hidden"], meetingUrl="hidden")
RECORDING = dict(recording_id=85, recorded_by=dict(email=EMAIL), title="Plan", created_at=END,
                 recording_start_time=START, recording_end_time=END, default_summary=dict(markdown_formatted="Action"),
                 share_url="hidden", transcript="hidden")
INCIDENT = dict(id="incident", status="triggered", title="Lag", created_at=START, urgency="high",
                service=dict(summary="Store"), assignments=[dict(assignee=ME)], summary="hidden")
ISSUE = dict(id="ticket", shortId="A-1", title="Error", level="warning", status="unresolved",
             assignedTo={**ME, "type": "user"}, lastSeen=START, metadata="hidden")
PROFILE = dict(data={**ME, "company_domain": "test-co", "company_id": 4})
ACTIVITY = dict(id=8, subject="Visit", type="meeting", owner_id=72, update_time=START, note="hidden", done=False)
CONTACT = dict(data=[dict(id="me", me=True)])
TASK = dict(id="task", title="Ship", updatedDate=START, responsibleIds=["me"], status="Active", description="hidden")
WORKSPACE = dict(data=dict(id=dict(workspace_id="ws", workspace_member_id=MEMBER)))
FOLLOW_UP = dict(id=dict(workspace_id="ws", task_id="task"), content_plaintext="Send demo", created_at=START,
                 is_completed=False, linked_records=["hidden"],
                 assignees=[dict(referenced_actor_type="workspace-member", referenced_actor_id=MEMBER)])
BOARD = dict(data=dict(me=ME, boards=[dict(id="19", columns=[dict(type="text"), dict(id="owners", type="people")])]))
ITEM = dict(id=7, name="Review", updated_at=START,
            column_values=[dict(id="owners", persons_and_teams=[{**ME, "kind": "person"}])])


def cal(data):
    return dict(status="success", data=data)


def board(*tasks):
    return dict(data=dict(boards=[dict(id="19", items_page=dict(items=tasks))]))


class TestWorkAccounts(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.calls = []
        self.connection = self.enterContext(patch.object(work, "HTTPSConnection"))
        self.connection.side_effect = self.connect

    def connect(self, host, timeout):
        self.assertGreater(timeout, 0)
        test = self

        class FakeConnection:
            def request(self, method, target, *, headers, body):
                self_target = urlsplit(target)
                test.assertNotIn(TOKEN, target)
                test.assertNotIn(TOKEN.encode(), body or b"")
                if host == "api.monday.com":
                    test.assertEqual(method, "POST")
                    test.assertTrue(json.loads(body)["query"].startswith("query "))
                    test.assertNotIn(b"mutation", body)
                else:
                    test.assertEqual(method, "GET")
                    test.assertIsNone(body)
                test.calls.append((host, self_target.path, parse_qs(self_target.query), headers, body))

            def getresponse(self):
                reply = test.replies.pop(0)
                if isinstance(reply, Exception):
                    raise reply
                self.status = reply if type(reply) is int else 200
                self.body = reply if isinstance(reply, bytes) else json.dumps(reply).encode()
                self.length = 0
                return self

            def read(self, size):
                return self.body[:size]

            def __enter__(self):
                return self

            def __exit__(self, *args):
                pass

            def close(self):
                pass

        return FakeConnection()

    def run_export(self, slug, *replies, account=None):
        self.replies = list(replies)
        count = work.export(slug, self.folder, TOKEN, account)
        self.assertFalse(self.replies)
        if not count:
            return []
        path = self.folder / f"{slug}.posfeed"
        payload = path.read_bytes()
        rows, (source, owner) = publish.batch(payload)
        self.assertEqual(slug, source)
        self.assertEqual(count, len(rows))
        self.assertEqual(0o600, path.stat().st_mode & 0o777)
        self.assertRegex(owner, r"^[a-f0-9]{64}$")
        for value in (TOKEN, EMAIL, "hidden"):
            self.assertNotIn(value.encode(), payload)
        for row in rows:
            self.assertEqual(row["timestamp"], STAMP)
        return rows

    def test_calendly_filters_and_cancellations(self):
        other = dict(EVENT, event_memberships=[dict(user="other")])
        old = dict(EVENT, start_time=(NOW - timedelta(days=20)).isoformat())
        row, = self.run_export("calendly", CAL_USER, dict(collection=[EVENT, other, old]))
        self.assertEqual(self.calls[-1][2]["user"], [CAL_USER["resource"]["uri"]])
        self.assertEqual(self.calls[0][3]["Authorization"], "Bearer " + TOKEN)
        revised, = self.run_export("calendly", CAL_USER, dict(collection=[dict(EVENT, status="canceled")]))
        self.assertEqual(row["id"], revised["id"])
        self.assertNotEqual(row["text"], revised["text"])

    def test_calcom_only_hosts_and_version(self):
        row, = self.run_export("calcom", cal(ME), cal([BOOKING, dict(BOOKING, hosts=[dict(id=10)])]))
        self.assertEqual(row["id"], "demo-uid")
        self.assertEqual(self.calls[-1][3]["cal-api-version"], "2026-05-01")
        self.assertEqual(self.calls[-1][2]["limit"], ["100"])

    def test_fathom_recording_email_and_summary(self):
        row, = self.run_export("fathom", dict(items=[RECORDING]), account=EMAIL.upper())
        self.assertIn("Action", row["text"])
        self.assertEqual(self.calls[-1][3]["X-Api-Key"], TOKEN)
        self.assertEqual(self.calls[-1][2]["recorded_by[]"], [EMAIL])
        self.assertEqual(self.calls[-1][2]["include_transcript"], ["false"])
        with self.assertRaises(ValueError):
            self.run_export("fathom", dict(items=[RECORDING]), account="other@example.invalid")

    def test_pagerduty_user_key_and_assignment(self):
        row, = self.run_export("pagerduty", dict(user=ME), dict(incidents=[INCIDENT]))
        self.assertIn("Store", row["text"])
        self.assertEqual(self.calls[-1][2]["user_ids[]"], ["72"])
        self.assertEqual(self.calls[-1][3]["Authorization"], "Token token=" + TOKEN)
        with self.assertRaises(ValueError):
            self.run_export("pagerduty", dict(user=ME), dict(incidents=[dict(INCIDENT, assignments=[])]))

    def test_sentry_org_and_individual_only(self):
        self.run_export("sentry", dict(user=ME), [ISSUE], account="example")
        self.assertEqual(self.calls[-1][1], "/api/0/organizations/example/issues/")
        self.assertEqual(self.calls[-1][2]["query"], ["is:unresolved assigned:me"])
        with self.assertRaises(ValueError):
            self.run_export("sentry", dict(user=ME), [dict(ISSUE, assignedTo=dict(id=72, type="team"))],
                            account="example")

    def test_wrike_request_and_recheck(self):
        self.run_export("wrike", CONTACT, dict(data=[TASK]))
        self.assertEqual(self.calls[0][2]["me"], ["true"])
        self.assertEqual(self.calls[-1][2]["responsibles"], ['["me"]'])
        with self.assertRaises(ValueError):
            self.run_export("wrike", CONTACT, dict(data=[dict(TASK, responsibleIds=["other"])]))

    def test_pipedrive_company_owner_and_deleted(self):
        row, = self.run_export("pipedrive", PROFILE, dict(data=[ACTIVITY, dict(ACTIVITY, is_deleted=True)]))
        self.assertIn("Open", row["text"])
        self.assertEqual(self.calls[0][:2], ("api.pipedrive.com", "/v1/users/me"))
        self.assertEqual(self.calls[-1][:2], ("test-co.pipedrive.com", "/api/v2/activities"))
        self.assertEqual(self.calls[-1][2]["owner_id"], ["72"])
        self.assertEqual(self.calls[-1][3]["x-api-token"], TOKEN)
        with self.assertRaises(ValueError):
            self.run_export("pipedrive", PROFILE, dict(data=[dict(ACTIVITY, owner_id=99)]))
        for domain in ["evil.invalid", "a@evil.invalid", "a/b", "evil:80", "a\r\n"]:
            before = len(self.calls)
            with self.assertRaises(ValueError):
                self.run_export("pipedrive", dict(data=dict(id=1, company_domain=domain)))
            self.assertEqual(len(self.calls), before + 1)

    def test_attio_member_and_workspace(self):
        self.run_export("attio", WORKSPACE, dict(data=[FOLLOW_UP]), account=MEMBER)
        self.assertEqual(self.calls[-1][2]["assignee"], [MEMBER])
        for invalid in [dict(FOLLOW_UP, assignees=[]), dict(FOLLOW_UP, id=dict(workspace_id="other"))]:
            with self.assertRaises(ValueError):
                self.run_export("attio", WORKSPACE, dict(data=[invalid]), account=MEMBER)

    def test_monday_uses_only_read_queries_and_no_team(self):
        team = dict(ITEM, column_values=[dict(id="owners", persons_and_teams=[dict(id=72, kind="team")])])
        row, = self.run_export("monday", BOARD, board(ITEM, team), account="19")
        self.assertEqual(row["id"], "19/7")
        self.assertEqual(self.calls[-1][3]["Authorization"], TOKEN)
        self.assertIn(b"assigned_to_me", self.calls[-1][4])
        with self.assertRaises(ValueError):
            self.run_export("monday", BOARD, dict(board(ITEM), errors=["partial"]), account="19")

    def test_invalid_input_never_sends_credentials(self):
        for slug, account in [("monday", '1"'), ("attio", "not-uuid"), ("fathom", None),
                              ("sentry", "../org"), ("other", None), ("fathom", TOKEN + "@example.invalid")]:
            with self.assertRaises(ValueError):
                work.export(slug, self.folder, TOKEN, account)
        with self.assertRaises(ValueError):
            work.export("calcom", self.folder, "bad\r\nheader")
        self.assertFalse(self.calls)

    def test_error_empty_retry_and_replay(self):
        self.run_export("calcom", cal(ME), cal([BOOKING]))
        path = self.folder / "calcom.posfeed"
        first = path.read_bytes()
        self.assertEqual(self.run_export("calcom", cal(ME), cal([])), [])
        for response in (302, 401, 403, 429, 503, TimeoutError(), b'{"x":1,"x":2}',
                         cal([BOOKING, BOOKING]), cal([dict(BOOKING, title=TOKEN)]),
                         cal([dict(BOOKING, start="2026-11-01T12:00:00")])):
            with self.assertRaises((ValueError, TimeoutError)):
                self.run_export("calcom", cal(ME), response)
            self.assertEqual(first, path.read_bytes())
        other = dict(id=12)
        with self.assertRaises(ValueError):
            self.run_export("calcom", cal(other), cal([dict(BOOKING, hosts=[other])]))
        self.run_export("calcom", cal(ME), cal([BOOKING]))
        self.assertEqual(first, path.read_bytes())

    def test_flat_packages_and_stdin(self):
        for slug in work.HOSTS:
            manifest = json.loads((ROOT / "connectors" / slug / "connector.json").read_bytes())
            self.assertEqual(manifest["sources"], [slug])
            for name, digest in manifest["runtime"]["files"].items():
                data = (ROOT / name).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), digest)
                (self.folder / Path(name).name).write_bytes(data)
        script = """
import json, runpy, sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import workaccounts as work
work.HTTPSConnection = lambda *a,**kw: sys.exit(99)
work.API.request = lambda api,path,**kw: json.loads(sys.argv[2])
runpy.run_path(str(Path(sys.argv[1])/'collect.py'), run_name='__main__')
"""
        job = dict(id="fathom", output=str(self.folder), token=TOKEN, account=EMAIL)
        for grant, code in ((job, 0), (dict(job, account=""), 1)):
            result = subprocess.run([sys.executable, "-IB", "-c", script, self.folder, json.dumps(dict(items=[RECORDING]))],
                                    input=json.dumps(grant).encode(), env={}, cwd="/", timeout=10, capture_output=True)
            self.assertEqual(result.returncode, code, result.stderr)
            self.assertEqual(result.stdout, b"")
            self.assertNotIn(TOKEN.encode(), result.stderr)
            self.assertNotIn(EMAIL.encode(), result.stderr)
        self.assertEqual(json.loads((self.folder / "fathom.posfeed").read_bytes())[0]["id"], "85")


if __name__ == "__main__":
    unittest.main()
