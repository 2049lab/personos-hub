"""Run the installed Microsoft worker against synthetic Graph pages, including retry paths."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_worker_contract import stage

HOST = "https://graph.microsoft.com"
INBOX = "/v1.0/me/mailFolders/inbox/messages/delta"
OWNER = "garden-user"
ACCOUNT = sha256(OWNER.encode()).hexdigest()
NOW = datetime(2026, 6, 12, 10, tzinfo=timezone.utc)
TOKEN = "synthetic-access-token"


def message(key, when=NOW):
    return {"id": str(key), "subject": f"Garden {key}", "receivedDateTime": when.isoformat(),
            "from": {"emailAddress": {"name": "Grower"}}, "body": "unrequested mail body"}


def page(*items, skip=None, delta="done", route=INBOX):
    key, parameter, token = ("nextLink", "$skiptoken", skip) if skip else ("deltaLink", "$deltatoken", delta)
    return {"value": items, "@odata." + key: HOST + route + "?" + parameter + "=" + token}


class Clock(datetime):
    @classmethod
    def now(cls, tz):
        return NOW.astimezone(tz)


class Response(io.BytesIO):
    @property
    def length(self):
        return len(self.getbuffer()) - self.tell()


class GraphDeltaTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.outputs = []
        self.requests = []
        stage(self.root, "microsoft-365", {})
        with patch.object(sys, "path", sys.path.copy()), patch.dict(sys.modules):
            for module in ("mail_cursor", "publish"):
                sys.modules.pop(module, None)
            self.worker = runpy.run_path(str(self.root / "collect.py"))
        self.state = None

    def sync(self, *pages, account=ACCOUNT, feeds="mail", commit=True, enabled=True):
        folder = self.root / str(len(self.outputs))
        folder.mkdir()
        self.outputs.append(folder)
        if self.state:
            (folder / ".mail-state.json").write_bytes(self.state)
        responses = iter([{"id": OWNER}, *pages])
        requests = self.requests

        class Connection:
            def __init__(conn, host, timeout):
                self.assertEqual(host, "graph.microsoft.com")
                self.assertLessEqual(timeout, 10)

            def request(conn, method, target, headers):
                self.assertEqual(method, "GET")
                self.assertEqual(headers["Authorization"], "Bearer " + TOKEN)
                self.assertIn('IdType="ImmutableId"', headers["Prefer"])
                requests.append(target)

            def getresponse(conn):
                payload = next(responses)
                status, data = payload if isinstance(payload, tuple) else (200, payload)
                reply = Response(json.dumps(data).encode())
                reply.status = status
                return reply

            def close(conn):
                pass

        collect = self.worker["collect"]
        with patch.dict(collect.__globals__, HTTPSConnection=Connection, datetime=Clock), patch.dict(
                os.environ, PERSONOS_MAIL_CURSOR="1" if enabled else "0"):
            collect(dict(id="microsoft-365", token=TOKEN, account=account, output=str(folder), feeds=feeds))
        self.assertIsNone(next(responses, None))
        proposal = folder / ".mail-next.json"
        if enabled and "mail" in feeds:
            saved = proposal.read_bytes()
            for private in (TOKEN, OWNER, "unrequested mail body", "Garden ", "Grower"):
                self.assertNotIn(private.encode(), saved)
            self.assertEqual(json.loads(saved)["owner"], ACCOUNT)
            if commit:
                self.state = saved
        else:
            self.assertFalse(proposal.exists())
        output = folder / "mail.posfeed"
        if not output.exists():
            return []
        self.assertNotIn("unrequested mail body", output.read_text())
        return json.loads(output.read_bytes())

    def test_subject_only(self):
        with patch.dict(os.environ, PERSONOS_MAIL_SUBJECT_ONLY="1"):
            row, = self.sync(page(message("x")))
        self.assertNotIn("Grower", str(row))
        self.assertIn("Garden x", row["text"])
        self.assertEqual(parse_qs(urlsplit(self.requests[1]).query)["$select"], ["id,subject,receivedDateTime"])

    def test_bootstrap_then_resume_a_burst_with_identical_times(self):
        old = message("old", NOW - timedelta(days=8))
        rows = self.sync(page(old, message("first"), delta="first"))
        self.assertEqual([row["title"] for row in rows], ["Garden first"])
        url = urlsplit(self.requests[1])
        self.assertEqual(url.path, INBOX)
        params = parse_qs(url.query)
        self.assertEqual(params["$select"], ["id,subject,from,receivedDateTime"])
        start = datetime.fromisoformat(params["$filter"][0].removeprefix("receivedDateTime ge "))
        self.assertEqual(NOW - start, timedelta(days=7))
        pages = [page(*(message(i) for i in range(n, n + 40)), skip=str(n + 40)) for n in range(0, 160, 40)]
        burst = self.sync(*pages)
        self.assertEqual(self.requests[3], INBOX + "?$deltatoken=first")
        self.assertTrue(json.loads(self.state)["more"])
        self.assertEqual(len(burst), 160)
        last = page(message(160), message(160), {"id": "x", "@removed": {"reason": "deleted"}},
                    {"id": "y", "isRead": True})
        retry = self.sync(last, commit=False)
        self.assertEqual(self.sync(last), retry)
        self.assertEqual(self.requests[-1], INBOX + "?$skiptoken=160")
        self.assertEqual(len({row["id"] for row in burst + retry}), 161)
        self.assertFalse(json.loads(self.state)["more"])
        self.assertEqual(self.sync(page()), [])
        self.assertEqual(self.requests[-1], INBOX + "?$deltatoken=done")

    def test_graph_odata_folder_id_and_opaque_paging(self):
        route = "/v1.0/me/mailfolders('AAQabc%3D')/messages/delta"
        self.sync(page(skip="G%2B0%3D", route=route), {"id": "AAQabc="}, page(message(1)))
        self.assertEqual(self.requests[-1], route + "?$skiptoken=G%2B0%3D")

    def test_invalid_progress_resets_once_and_never_follows_error_url(self):
        self.sync(page(delta="expired"))
        initial = self.requests[1]
        for failure in [(410, {}), (400, {"error": {"code": "syncStateNotFound"}})]:
            with self.subTest(failure=failure):
                rows = self.sync(failure, page(message(2)))
                self.assertEqual(self.requests[-1], initial)
                self.assertEqual(len(rows), 1)
        for status in (400, 401, 403, 429, 503):
            with self.subTest(status=status), self.assertRaises(ValueError):
                self.sync((status, {"error": {"code": "ordinaryError"}}))
            self.assertFalse((self.outputs[-1] / ".mail-next.json").exists())
        with self.assertRaises(ValueError):
            self.sync((410, {}), (410, {}))

    def test_5000_filtered_limit_restarts_without_filter_and_keeps_cutoff(self):
        pages = [page(*(message(i) for i in range(n, n + 100)), skip=str(n + 100) if n < 4900 else None)
                 for n in range(0, 5000, 100)]
        ids = set()
        for batch in range(0, len(pages), 4):
            ids.update(row["id"] for row in self.sync(*pages[batch:batch + 4]))
        self.assertEqual(len(ids), 5000)
        self.assertTrue(json.loads(self.state)["more"])
        rows = self.sync(page(message(5000), message(5001, NOW - timedelta(days=8))))
        self.assertNotIn("$filter", parse_qs(urlsplit(self.requests[-1]).query))
        self.assertEqual([row["title"] for row in rows], ["Garden 5000"])

    def test_reject_scope_change_or_malformed_response_before_commit(self):
        for link in [
            HOST + INBOX + "?$skiptoken=t&$select=body", HOST + INBOX + "?$skiptoken=x#bad",
            HOST + INBOX.replace("inbox", "sentitems") + "?$skiptoken=t",
            HOST + "/v1.0/me/messages/delta?$skiptoken=t", "http://graph.microsoft.com" + INBOX + "?$skiptoken=t",
            "https://graph.microsoft.com@other.invalid" + INBOX + "?$skiptoken=t",
        ]:
            with self.subTest(link=link), self.assertRaises(ValueError):
                self.sync({"value": [], "@odata.nextLink": link}, {"id": "actual-inbox"})
            self.assertFalse((self.outputs[-1] / ".mail-next.json").exists())
        for bad in [{"value": []}, page({"id": "partial"}), dict(page(), **{"@odata.nextLink": "bad"})]:
            with self.subTest(bad=bad), self.assertRaises((ValueError, KeyError)):
                self.sync(bad)
        with self.assertRaises(ValueError):
            self.sync(page(skip="a"), page(skip="a"))
        with self.assertRaises(ValueError):
            self.sync(account="another-account")
        self.sync(page())
        self.state = self.state.replace(ACCOUNT.encode(), b"another-account")
        with self.assertRaises(ValueError):
            self.sync()

    def test_legacy_record_identity_and_non_mail_feeds(self):
        row, = self.sync({"value": [message(1)]}, enabled=False)
        self.assertEqual(row["id"], "mail-" + sha256(b"1").hexdigest())
        self.assertEqual(self.sync(page(message(1)), {"value": []}, feeds="mail,contacts"), [row])
        self.sync({"value": []}, feeds="contacts")
        with self.assertRaises(ValueError):
            self.sync(page(message(2)), (503, {}), feeds="mail,contacts")
        self.assertFalse((self.outputs[-1] / ".mail-next.json").exists())


if __name__ == "__main__":
    unittest.main()
