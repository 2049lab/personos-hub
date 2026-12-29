"""Validate the selected-feed boundary against a synthetic Zoho Self Client."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import publish

SPEC = spec_from_file_location("zoho_worker", ROOT / "shared/zoho/collect.py")
zoho = module_from_spec(SPEC)
SPEC.loader.exec_module(zoho)

CLIENT = "local-client-only"
SECRET = "fictional-client-secret"
REFRESH = "fictional-refresh"
ACCESS = "fictional-access"
OWNER = "sample-account"
GRANT = dict(id="zoho-office", clientID=CLIENT, clientSecret=SECRET, refreshToken=REFRESH, account=OWNER)
TOKEN = dict(access_token=ACCESS, api_domain="https://www.zohoapis.com", expires_in=3600)
NOW = datetime.now(timezone.utc).replace(microsecond=0)
MILLIS = str(int(NOW.timestamp() * 1000))
INBOX = dict(folderType="Inbox", folderId="2")
MAIL = dict(messageId="3", folderId="2", receivedTime=MILLIS, subject="Meeting",
            fromAddress="test@example.invalid", summary="hidden")
TASK = dict(id="4", namespaceId="5", title="Bake", status="Open", description="Bread", owner="hidden",
            modifiedTime="2026-02-11T09:30:00+05:30", dueDate="12/02/2026")
NOTE = dict(entityId="6", namespaceId="5", title="Book", content="Draft", modifiedTime=MILLIS)
CAL = dict(uid="cal==", isdefault=True, timezone="Asia/Shanghai", privilege="owner")
EVENT = dict(uid="item@example.invalid", caluid="cal==", title="Picnic", organizer="hidden",
             dateandtime=dict(start="20260210T123000+0800", end="20260210T130000+0800"))
TASK_SCOPE = "ZohoMail.tasks.READ"


def ok(data):
    return dict(status={"code": 200}, data=data)


class TestZoho(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.calls = []
        self.responses = []
        self.enterContext(patch.object(zoho, "HTTPSConnection", self.connect))

    def connect(self, host, timeout):
        self.assertIn(timeout, range(1, 16))
        test = self

        class Connection:
            def request(self, method, path, *, body, headers):
                url = urlsplit(path)
                test.assertFalse(url.netloc)
                test.calls.append((method, host, url.path, parse_qs(url.query)))
                for secret in (CLIENT, SECRET, REFRESH, ACCESS, OWNER):
                    test.assertNotIn(secret, path)
                if host == "accounts.zoho.com":
                    test.assertEqual((method, path), ("POST", "/oauth/v2/token"))
                    test.assertEqual(parse_qs(body.decode()), dict(grant_type=["refresh_token"], client_id=[CLIENT],
                                                                 client_secret=[SECRET], refresh_token=[REFRESH]))
                    test.assertNotIn("Authorization", headers)
                else:
                    test.assertIn(host, {"mail.zoho.com", "calendar.zoho.com"})
                    test.assertEqual(method, "GET")
                    test.assertIsNone(body)
                    test.assertEqual(headers["Authorization"], "Zoho-oauthtoken " + ACCESS)

            def getresponse(self):
                value = test.responses.pop(0)
                self.status = value if type(value) is int else 200
                self.body = json.dumps(value).encode()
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

        return Connection()

    def run_feeds(self, feeds, *responses):
        self.responses = list(responses)
        zoho.collect(dict(GRANT, feeds=feeds, output=str(self.folder)))
        self.assertFalse(self.responses)

    def read_feed(self, kind):
        data = (self.folder / f"{kind}.posfeed").read_bytes()
        for value in (CLIENT, SECRET, REFRESH, ACCESS, OWNER, "hidden"):
            self.assertNotIn(value.encode(), data)
        rows, (source, owner) = publish.batch(data)
        self.assertEqual(source, "zoho" + kind)
        self.assertRegex(owner, "^[a-f0-9]{64}$")
        return rows

    def test_one_refresh_for_all_resources(self):
        later = EVENT | dict(dateandtime={"start": "20260212", "end": "20260213"})
        self.run_feeds("mail,tasks,notes,calendar", TOKEN, ok([dict(type="IMAP_ACCOUNT", accountId="99"),
                       dict(type="ZOHO_ACCOUNT", accountId="1")]), ok([dict(folderType="Sent"), INBOX]), ok([MAIL]),
                       ok(dict(tasks=[TASK])), ok(dict(list=[NOTE])),
                       dict(calendars=[CAL, dict(isdefault=True, privilege="reader")]), dict(events=[EVENT, later]))
        self.assertEqual([v[2] for v in self.calls], ["/oauth/v2/token", "/api/accounts", "/api/accounts/1/folders",
                         "/api/accounts/1/messages/view", "/api/tasks/me", "/api/notes/me", "/api/v1/calendars",
                         "/api/v1/calendars/cal==/events"])
        self.assertEqual(self.calls[3][3]["folderId"], ["2"])
        self.assertEqual(self.calls[6][3], {"category": ["own"]})
        self.assertEqual(self.calls[7][3]["byinstance"], ["true"])
        window = json.loads(self.calls[7][3]["range"][0])
        self.assertEqual(datetime.fromisoformat(window["end"]) - datetime.fromisoformat(window["start"]), timedelta(days=21))
        mail, = self.read_feed("mail")
        self.assertEqual(mail["text"], MAIL["fromAddress"])
        task, = self.read_feed("tasks")
        self.assertEqual(task["timestamp"], "2026-02-11T04:00:00Z")
        self.assertIn("Bread", task["text"])
        note, = self.read_feed("notes")
        self.assertEqual(note["text"], "Draft")
        event, repeat = self.read_feed("calendar")
        self.assertNotEqual(event["id"], repeat["id"])
        self.assertEqual(event["timestamp"], "2026-02-10T04:30:00Z")
        self.assertEqual(repeat["timestamp"], "2026-02-11T16:00:00Z")

    def test_only_selected_endpoint_and_stable_edits(self):
        token = TOKEN | dict(scope=TASK_SCOPE)
        self.run_feeds("tasks", token, ok(dict(tasks=[TASK], paging=dict(nextPage="https://hidden.invalid/"))))
        first, = self.read_feed("tasks")
        self.run_feeds("tasks", token, ok(dict(tasks=[TASK | dict(status="Done")])))
        updated, = self.read_feed("tasks")
        self.assertEqual(first["id"], updated["id"])
        self.assertNotEqual(first["text"], updated["text"])
        self.assertEqual([v[2] for v in self.calls], ["/oauth/v2/token", "/api/tasks/me"] * 2)

    def test_bad_grants_blocked_before_refresh(self):
        for selection in ("", "tasks,tasks", "mail,", "groups", "notes,unknown"):
            with self.assertRaises(ValueError):
                self.run_feeds(selection)
        self.assertFalse(self.calls)

    def test_refresh_rejection_scope_mismatch_and_host_substitution(self):
        for bad in (302, 401, 429, dict(error="invalid_client"), TOKEN | dict(scope=TASK_SCOPE),
                    TOKEN | dict(api_domain="https://mail.zoho.com.invalid")):
            before = len(self.calls)
            with self.assertRaises(ValueError):
                self.run_feeds("mail", bad)
            self.assertEqual(len(self.calls), before + 1)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_partial_failure_and_secret_echo(self):
        for bad in (303, 403, 429, dict(status={"code": 401}), ok(dict(list=[NOTE | dict(content=SECRET)]))):
            with self.assertRaises(ValueError):
                self.run_feeds("tasks,notes", TOKEN, ok(dict(tasks=[TASK])), bad)
            self.assertEqual(list(self.folder.iterdir()), [])

    def test_only_owner_calendar_and_validated_path(self):
        for broken in (CAL | dict(privilege="reader"), CAL | dict(uid="../untrusted"), CAL | dict(isdefault=False)):
            with self.assertRaises(ValueError):
                self.run_feeds("calendar", TOKEN, dict(calendars=[broken]))
        with self.assertRaises(ValueError):
            self.run_feeds("calendar", TOKEN, dict(calendars=[CAL]), dict(events=[EVENT | dict(caluid="wrong")]))

    def test_system_inbox_wins_over_custom_folders_with_inbox_type(self):
        account = ok([dict(type="ZOHO_ACCOUNT", accountId="1")])
        custom = dict(folderType="Inbox", folderId="8", folderName="test", path="/test")
        system = INBOX | dict(path="/Inbox", folderName="Inbox")
        for folders in ([custom, system], [system, custom], [INBOX | dict(folderName="Inbox")]):
            self.run_feeds("mail", TOKEN, account, ok(folders), ok([MAIL]))
            self.assertEqual(self.calls[-1][3]["folderId"], ["2"])
        for folders in ([custom], [system, system | dict(folderId="9")],
                        [INBOX, INBOX | dict(folderId="9")], [INBOX | dict(folderName="test")],
                        [INBOX | dict(path="/other/Inbox")]):
            before = len(self.calls)
            with self.assertRaises(ValueError):
                self.run_feeds("mail", TOKEN, account, ok(folders))
            self.assertEqual(len(self.calls), before + 3)

    def test_empty_result_and_wrong_folder(self):
        prefix = [TOKEN, ok([dict(type="ZOHO_ACCOUNT", accountId="1")]), ok([INBOX])]
        with self.assertRaises(ValueError):
            self.run_feeds("mail", *prefix, ok([MAIL | dict(folderId="9")]))
        self.run_feeds("mail", *prefix, ok([]))
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_flat_install_does_not_log_secrets(self):
        spec = json.loads((ROOT / "connectors/zoho-office/connector.json").read_bytes())
        for name, digest in spec["runtime"]["files"].items():
            data = (ROOT / name).read_bytes()
            self.assertEqual(sha256(data).hexdigest(), digest)
            (self.folder / Path(name).name).write_bytes(data)
        payload = dict(GRANT, output=str(self.folder), feeds="unknown")
        result = subprocess.run([sys.executable, "-IB", str(self.folder / "collect.py")],
                                input=json.dumps(payload).encode(), capture_output=True, timeout=8)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")
        self.assertEqual(result.stderr, b"Zoho sync failed. Check credentials and selected read permissions.\n")


if __name__ == "__main__":
    unittest.main()
