"""Exercise the installed worker offline and inspect the exact request boundaries."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cases_v2ex import MEMBER, ORIGIN, OWNER, notification
from test_worker_contract import stage
from worker_transport import Reply

TOKEN = "fixture-pat-only"


def response(value, status=200, remaining="99"):
    reply = Reply(json.dumps(value).encode())
    reply.status = status
    reply.headers = {"x-rate-limit-remaining": remaining}
    return reply


class V2EXTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.feed = self.folder / "v2ex.posfeed"
        stage(self.folder, "v2ex", {})
        self.https = self.enterContext(patch("http.client.HTTPSConnection"))
        with patch.object(sys, "path", sys.path.copy()), patch.dict(sys.modules):
            self.collect = runpy.run_path(str(self.folder / "collect.py"))["collect"]
        self.grant = dict(id="v2ex", output=str(self.folder), token=TOKEN)

    def send(self, *replies):
        self.https.reset_mock()
        client = self.https.return_value
        client.getresponse.side_effect = replies
        self.collect(self.grant)
        return client.request.call_args_list

    def read(self, *items, owner=OWNER):
        return self.send(response(dict(success=True, result=dict(id=owner))),
                         response(dict(success=True, result=list(items))))

    def test_bearer_only_receiver_filter_and_replay(self):
        reply = notification(4, payload=TOKEN, payload_rendered="hidden")
        mention = notification(7, "里提到了你", "Basil &amp; tea", "/t/291?p=2#r_99")
        other = notification(8, "感谢了你", "hidden 回复了你")
        calls = self.read(reply, other, mention, reply)
        for call in self.https.call_args_list:
            self.assertEqual(call.args, (ORIGIN,))
            self.assertTrue(0 < call.kwargs["timeout"] <= 30)
        self.assertEqual([call.args for call in calls],
                         [("GET", "/api/v2/member"), ("GET", "/api/v2/notifications")])
        for call in calls:
            self.assertEqual(call.kwargs["headers"]["Authorization"], "Bearer " + TOKEN)
        data = self.feed.read_bytes()
        for value in (b"hidden", TOKEN.encode(), b"<a", b"p=2", b"#r_"):
            self.assertNotIn(value, data)
        rows = json.loads(data)
        self.assertEqual([row["id"] for row in rows], ["7", "4"])
        self.assertIn("Basil & tea", rows[0]["title"])
        self.assertIn("提及", rows[0]["title"])
        self.assertIn("https://www.v2ex.com/t/291", rows[0]["text"])
        self.assertIn("回复", rows[1]["title"])
        self.assertEqual(rows[1]["timestamp"], "2026-01-01T00:00:04Z")
        self.assertTrue(all(row["account"] == sha256(b"v2ex/571").hexdigest() for row in rows))
        self.read(mention, reply)
        self.assertEqual(data, self.feed.read_bytes())

    def test_headers_never_export_private_links_or_foreign_origins(self):
        self.read(notification(1, title="https://hidden:secret@example.invalid/token", target="/t/13?key=hidden"),
                  notification(2, title="hidden", target="https://other.invalid/t/13"),
                  notification(3, title=TOKEN), notification(4, title="hidden", target="//other.invalid/t/21"),
                  notification(5, title="hidden", target="https://hidden@www.v2ex.com/t/154"),
                  notification(6, text="hidden reply body"))
        data = self.feed.read_bytes()
        self.assertNotIn(b"hidden", data)
        self.assertNotIn(TOKEN.encode(), data)
        self.assertIn(b"https://www.v2ex.com/t/13", data)
        self.assertNotIn(b"?key", data)

    def test_access_and_rate_limit_stop_without_retry(self):
        for bad in [response({"success": False}), response(MEMBER, 429), response(MEMBER, 302),
                    response(MEMBER, 401), response(MEMBER, remaining="0"),
                    response(dict(success=True, result=dict(id=False)))]:
            with self.assertRaises(ValueError):
                self.send(bad)
            self.assertEqual(self.https.return_value.request.call_count, 1)
            self.assertFalse(self.feed.exists())
        with self.assertRaises(ValueError):
            self.send(response(MEMBER), response(dict(success=False, message=TOKEN)))
        self.assertEqual(self.https.return_value.request.call_count, 2)
        self.assertFalse(self.feed.exists())

    def test_invalid_or_mixed_results_cancel_entire_batch(self):
        self.read()
        self.assertFalse(self.feed.exists())
        for item in [notification(1, for_member_id=OWNER + 1), notification(2, for_member_id=None),
                     notification(3, created=False), notification(4, created=-8), notification(True),
                     notification(5, text=None), notification(11, title="Conflicting record")]:
            with self.assertRaises(ValueError):
                self.read(notification(11), item)
            self.assertFalse(self.feed.exists())
        self.read(notification(1))
        original = self.feed.read_bytes()
        with self.assertRaises(ValueError):
            self.read(notification(1, for_member_id=581), owner=581)
        self.assertEqual(original, self.feed.read_bytes())

    def test_invalid_token_rejected_before_connecting(self):
        for token in ("", "https://hidden:pass@example.invalid/", "token\r\nHeader: value"):
            with self.assertRaises(ValueError):
                self.collect(self.grant | dict(token=token))
        self.https.assert_not_called()


if __name__ == "__main__":
    unittest.main()
