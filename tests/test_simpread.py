"""Synthetic SimpRead wire tests. No installed app or real account is used."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import importlib.util
from io import BytesIO
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
original = sys.path[:]
try:
    sys.path[:0] = [str(ROOT / "shared/snapshots"), str(ROOT / "tests")]
    from cases_simpread import cases
    from publish import batch
    spec = importlib.util.spec_from_file_location("simpread_account", ROOT / "connectors/simpread/account_scope.py")
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
finally:
    sys.path[:] = original

NOW = datetime(2026, 5, 29, 16, 0)
TOKEN = "test-fixture&another=1+?/%"
ACCOUNT = "fixture-library"


class SimpReadTests(unittest.TestCase):
    def setUp(self):
        self.payload = cases()["simpread"]["replies"][0][2]
        self.payload["query"]["token"] = TOKEN
        self.item = self.payload["data"][0]
        self.item.update(create="2026年05月29日 10:00:00")
        self.wire = []

    def read(self, token=TOKEN, account=ACCOUNT, status=200, raw=None, truncated=False):
        wire = self.wire
        if raw is None:
            raw = json.dumps(self.payload).encode()

        class Connection:
            def __init__(self, host, port, *, timeout):
                self.address = host, port, timeout

            def request(self, method, target, headers):
                wire.append((self.address, method, target, headers))
                self.response = BytesIO(raw)
                self.response.status = status
                self.response.length = 1 if truncated else 0

            def getresponse(self):
                return self.response

            def close(self):
                self.response.close()

        with patch.object(reader, "HTTPConnection", Connection):
            return reader.recent(account, token, NOW)

    def test_one_fixed_request_no_token_or_query_echo(self):
        self.item.update(annotations=[{"text": "private annotation"}], desc="private description", note="private note")
        rows = self.read()
        self.assertEqual(self.wire, [(("127.0.0.1", 7026, 10), "GET",
                                      "/api/unrdist?date=last7&fields=idx,title,url,create,tags&token=" + quote(TOKEN, safe=""),
                                      {"Accept": "application/json"})])
        raw = json.dumps(rows).encode()
        self.assertEqual(batch(raw)[0], rows)
        for secret in (TOKEN, quote(TOKEN, safe=""), "private", "secret", ACCOUNT):
            self.assertNotIn(secret.encode(), raw)
        self.assertEqual(rows[0]["text"], "Migratory birds\nhttps://example.org/articles/migration\n#Biology/Birds #读书")
        stamp = datetime(2026, 5, 29, 10).astimezone(timezone.utc).isoformat()
        self.assertEqual(rows[0]["timestamp"], stamp)

    def test_title_url_and_tag_parameter_leaks(self):
        self.item.update(title=self.item["url"], tags=["safe", "http://host.example/?session=private", "token=private"])
        row = self.read()[0]
        self.assertEqual(row["title"], "https://example.org/articles/migration")
        self.assertEqual(row["text"], "https://example.org/articles/migration\n#safe")
        self.item["title"] = "Article " + quote(TOKEN, safe="")
        self.assertNotIn(quote(TOKEN, safe=""), self.read()[0]["text"])
        self.item["title"] = "Article with secret-key"
        self.assertRaises(ValueError, self.read, token="secret-key")

    def test_skip_private_locations_and_strip_sensitive_paths(self):
        for path in ("file:///Users/example/file", "https://127.0.0.1/data", "http://localhost:7026",
                     "https://router.local/path", "https://[::1]/", "https://reader:secret@example.org/",
                     "javascript:alert(1)", "https://x.example:8443/", "https://example.org\\@other.example"):
            with self.subTest(path=path):
                self.item["url"] = path
                self.assertEqual(self.read(), [])
        for suffix in ("/invite/secret", "/%74oken/secret", "/foo%3Fauth%3Dsecret", "/../secret",
                       "/f84a28282dfb4e52ad927c59b2548169", "/foo;sid=secret", "/reset-password/secret"):
            with self.subTest(suffix=suffix):
                self.assertEqual(reader.public_link("https://example.org" + suffix), "https://example.org")

    def test_boundaries_use_seven_local_calendar_days(self):
        instants = [NOW, datetime(2026, 5, 23), datetime(2026, 5, 22, 23, 59), NOW + timedelta(seconds=1)]
        self.payload.update(total=4, data=[
            dict(self.item, idx=index, create=stamp.strftime("%Y年%m月%d日 %H:%M:%S"), title=str(index))
            for index, stamp in enumerate(instants)])
        self.assertEqual([r["title"] for r in self.read()], ["0", "1"])

    def test_identity_is_stable_across_edit_and_key_rotation(self):
        before = self.read()[0]
        self.item.update(title="Winter migration", idx="12", tags=["New"])
        after = self.read(token="rotated-token")[0]
        self.assertEqual(before["id"], after["id"])
        self.assertEqual(before["account"], after["account"])
        self.assertNotEqual(before["text"], after["text"])
        self.assertNotEqual(after["account"], self.read(account="other-library")[0]["account"])
        self.item.update(create="2026年05月29日 10:00:01")
        self.assertNotEqual(after["id"], self.read()[0]["id"])

    def test_disabled_access_bad_token_redirect_and_invalid_wire(self):
        for options in (dict(status=301), dict(status=403), dict(status=422), dict(truncated=True),
                        dict(raw=b'{"status":403,"message":"disabled"}'), dict(raw=b'{"status":422,"data":[],"total":0}'),
                        dict(raw=b'{"total":1,"data":[]}'), dict(raw=b'{"total":0,"data":[],"data":[]}'),
                        dict(raw=b'{"total":0,"data":[],"query":{"date":"last30"}}')):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.read(**options)
        self.assertEqual(len(self.wire), 9)
        with patch.object(reader, "MAX_REPLY", 32):
            self.assertRaises(ValueError, self.read)

    def test_credential_and_selection_are_required(self):
        for options in (dict(token=""), dict(token="unsafe\nvalue"), dict(account=""), dict(account=" A\nB")):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.read(**options)
        self.assertEqual(self.wire, [])

    def test_zero_results_invalid_ids_and_conflicting_rows(self):
        self.assertEqual(self.read(raw=b"[]"), [])
        self.assertEqual(self.read(raw=b'{"total":0,"data":[]}'), [])
        self.payload.update(total=2, data=[self.item, self.item.copy()])
        self.assertEqual(len(self.read()), 1)
        self.item.update(title="Conflicting copy")
        self.assertRaises(ValueError, self.read)
        for item in (dict(idx=False), dict(idx=-1), dict(create="bad date"), dict(tags="private")):
            with self.subTest(item=item), self.assertRaises(ValueError):
                self.payload.update(total=1, data=[dict(self.item, **item)])
                self.read()

    def test_recent_window_order_and_cap(self):
        self.payload.update(total=180, data=[
            dict(self.item, idx=i, create=(NOW - timedelta(minutes=i)).strftime("%Y-%m-%d %H:%M:%S"), title=str(i))
            for i in reversed(range(180))])
        rows = self.read()
        self.assertEqual(len(rows), 150)
        self.assertEqual(rows[0]["title"], "0")
        self.assertEqual(rows[-1]["title"], "149")
