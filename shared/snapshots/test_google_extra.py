"""Synthetic gws fixtures. No installed CLI, login or Google API calls."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import google_extra as extra
import publish

EMAIL = "demo@example.invalid"
TIME = "2026-03-12T09:30:00.123456789Z"
DRIVE = {"user": {"permissionId": "drive-owner", "emailAddress": EMAIL}}
PROFILE = {"resourceName": "people/owner", "emailAddresses": [
    {"value": "hidden", "metadata": {"verified": True}},
    {"value": EMAIL, "metadata": {"primary": True, "verified": True}},
]}
FILE = {"id": "item", "name": "Report", "mimeType": "text/plain", "modifiedTime": TIME,
        "trashed": False, "description": "hidden", "webViewLink": "https://example.invalid/signed?hidden"}
TASK = {"id": "task", "title": "Submit", "updated": TIME, "due": "2026-03-14T00:00:00Z",
        "notes": "Check table", "status": "needsAction", "links": ["hidden"]}
CONTACT = {"metadata": {"sources": [{"type": "CONTACT", "id": "contact-id", "updateTime": TIME}]},
           "names": [{"metadata": {"primary": True}, "displayName": "Casey"}],
           "emailAddresses": [{"metadata": {}, "value": "hidden"},
                              {"metadata": {"primary": True}, "value": "casey@example.invalid"}],
           "phoneNumbers": [{"metadata": {"primary": True}, "value": "+1 202 555 0101"}],
           "biographies": ["hidden"]}


class GoogleExtraTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.calls = []
        self.replies = []
        self.enterContext(patch.object(subprocess, "run", side_effect=self.reply))

    def reply(self, args, **params):
        self.assertEqual(args[0], "gws")
        self.assertEqual(args[-4:-1], ["--format", "json", "--params"])
        self.assertNotIn(EMAIL, " ".join(args))
        self.assertNotIn("gmail", args)
        self.assertIn(args[-5], ["list", "get"])
        self.assertGreater(params["timeout"], 0)
        self.assertEqual(params["stderr"], subprocess.DEVNULL)
        self.calls.append((" ".join(args[1:-4]), json.loads(args[-1])))
        result = self.replies.pop(0)
        if isinstance(result, BaseException):
            raise result
        return subprocess.CompletedProcess(args, 0, json.dumps(result).encode())

    def collect(self, slug, replies, limit=100):
        self.replies = list(replies)
        count = extra.export(slug, self.folder, EMAIL.upper(), limit)
        self.assertEqual(self.replies, [])
        if not count:
            return []
        path = self.folder / (slug + ".posfeed")
        rows, (source, account) = publish.batch(path.read_bytes())
        self.assertEqual(count, len(rows))
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(slug, source)
        self.assertRegex(account, "^[a-f0-9]{64}$")
        for hidden in [EMAIL, "hidden", "people/owner", "drive-owner", "contact-id"]:
            self.assertNotIn(hidden, path.read_text())
        return rows

    def test_drive_selected_fields_scope_and_pages(self):
        replies = [DRIVE, {"files": [FILE], "nextPageToken": "cursor"}, DRIVE,
                   {"files": [FILE | {"id": "next"}, FILE | {"trashed": True},
                              FILE | {"mimeType": extra.FOLDER_MIME}]}, DRIVE]
        rows = self.collect("googledrive", replies)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["timestamp"], "2026-03-12T09:30:00+00:00")
        self.assertIn("https://drive.google.com/open?id=item", rows[0]["text"])
        self.assertEqual(self.calls[0][0], "drive about get")
        self.assertEqual(self.calls[3][0], "drive files list")
        self.assertEqual(self.calls[3][1]["pageToken"], "cursor")
        self.assertEqual(self.calls[1][1]["orderBy"], "modifiedTime desc")
        self.assertNotIn("owners", self.calls[1][1]["fields"])
        self.assertIn("trashed = false", self.calls[1][1]["q"])

    def test_tasks_are_open_and_namespaced_by_list(self):
        lists = [{"id": "one", "title": "Project"}, {"id": "two", "title": "Planning"}]
        page = {"items": [TASK, TASK | {"hidden": True}, TASK | {"status": "completed"}, {"deleted": True}]}
        rows = self.collect("googletasks", [PROFILE, {"items": lists}, PROFILE, page, PROFILE, page, PROFILE])
        self.assertNotEqual(rows[0]["id"], rows[1]["id"])
        self.assertEqual(rows[0]["text"], "Project\n2026-03-14\nCheck table")
        self.assertEqual(self.calls[1][0], "tasks tasklists list")
        self.assertEqual(self.calls[3][0], "tasks tasks list")
        for index, group in [(3, "one"), (5, "two")]:
            params = self.calls[index][1]
            self.assertEqual(params["tasklist"], group)
            self.assertFalse(any(params[key] for key in ["showDeleted", "showHidden", "showCompleted", "showAssigned"]))

    def test_contacts_primary_only_and_replay(self):
        page = {"connections": [CONTACT, {"metadata": {"deleted": True}}]}
        first = self.collect("googlecontacts", [PROFILE, page, PROFILE])[0]
        second = self.collect("googlecontacts", [PROFILE, page, PROFILE])[0]
        self.assertEqual(first, second)
        self.assertEqual(first["title"], "Casey")
        self.assertEqual(first["text"], "casey@example.invalid\n+1 202 555 0101")
        self.assertEqual(self.calls[0][0], "people people get")
        self.assertEqual(self.calls[0][1]["sources"], ["READ_SOURCE_TYPE_PROFILE"])
        command, params = self.calls[1]
        self.assertEqual(command, "people people connections list")
        self.assertEqual(params["sources"], ["READ_SOURCE_TYPE_CONTACT"])
        self.assertNotIn("biographies", params["personFields"])
        self.assertEqual(params["sortOrder"], "LAST_MODIFIED_DESCENDING")

    def test_wrong_account_never_starts_collection(self):
        wrong = {"metadata": {"primary": True, "verified": True}, "value": "other@example.invalid"}
        unverified = {"metadata": {"primary": True}, "value": EMAIL}
        for slug, user in [("googlecontacts", PROFILE | {"emailAddresses": [wrong]}),
                           ("googletasks", PROFILE | {"emailAddresses": [unverified]}),
                           ("googledrive", {"user": {"emailAddress": "other@example.invalid", "permissionId": "x"}})]:
            self.calls.clear()
            with self.assertRaises(extra.google.ExportError):
                self.collect(slug, [user])
            self.assertEqual(len(self.calls), 1)
        self.assertFalse(list(self.folder.glob("*.posfeed")))

    def test_account_changes_during_request_do_not_publish(self):
        for slug, page in [("googlecontacts", {"connections": [CONTACT]}), ("googletasks", {"items": []})]:
            with self.assertRaises(extra.google.ExportError):
                self.collect(slug, [PROFILE, page, PROFILE | {"resourceName": "people/replaced"}])
        self.assertFalse(list(self.folder.glob("*.posfeed")))

    def test_rate_failure_later_page_or_switched_principal_keep_last_good_file(self):
        self.collect("googledrive", [DRIVE, {"files": [FILE]}, DRIVE])
        path = self.folder / "googledrive.posfeed"
        before = path.read_bytes()
        switch = {"user": {"permissionId": "other-owner", "emailAddress": EMAIL}}
        page = {"files": [FILE | {"name": "Edited"}]}
        for replies in ([DRIVE, page, switch], [switch, page, switch],
                        [DRIVE, page | {"nextPageToken": "second"}, DRIVE, {"error": "hidden"}],
                        [DRIVE, page | {"incompleteSearch": True}, DRIVE],
                        [DRIVE, {"files": [FILE, FILE]}, DRIVE],
                        [DRIVE, TimeoutError()]):
            with self.assertRaises((extra.google.ExportError, publish.FeedError, OSError)):
                self.collect("googledrive", replies)
            self.assertEqual(before, path.read_bytes())
        self.assertEqual(self.collect("googledrive", [DRIVE, {"files": []}, DRIVE]), [])
        self.assertEqual(before, path.read_bytes())

    def test_malformed_contact_and_unrelated_service_rejected(self):
        data = CONTACT | {"metadata": {"sources": [{"type": "OTHER_CONTACT"}]}}
        with self.assertRaises(extra.google.ExportError):
            self.collect("googlecontacts", [PROFILE, {"connections": [data]}, PROFILE])
        self.calls.clear()
        with self.assertRaises(extra.google.ExportError):
            self.collect("gmail", [])
        self.assertFalse(self.calls)


if __name__ == "__main__":
    unittest.main()
