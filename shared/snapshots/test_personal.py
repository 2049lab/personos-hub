"""Replay personal service grants offline and verify the staged worker contract."""
from datetime import datetime
from hashlib import sha256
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
sys.path[:0] = [str(HERE), str(HERE.parent / "personal")]
import personal
import publish

TOKEN = "synthetic-secret-only"
LABEL = "local-account-alias"
DATE = "2026-02-04T12:00:00Z"
USER = dict(id=14, email="excluded")
URL = "https://example.invalid/page?excluded=yes#excluded"
POST = dict(hash="bookmark", description="Reading", href=URL, extended="Chapter 1", tags="prose", time=DATE)
PUSH = dict(iden="push", active=True, type="link", direction="self", sender_iden="me", receiver_iden="me",
            created=datetime.fromisoformat(DATE).timestamp(), title="Reading", url=URL, body="Chapter 2")
HIGHLIGHT = dict(id=5, text="Plants", note="Gardening", highlighted_at=None, created_at=DATE,
                 tags=[dict(name="spring")], readwise_url=URL, external_id="excluded")
ARTICLE = dict(id="doc", title="Flowers", category="article", location="later", author="Jo", saved_at=DATE,
               notes="Tulips", source_url=URL, html_content="excluded")


class TestPersonal(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.calls = []
        self.responses = []
        self.enterContext(patch.object(personal, "HTTPSConnection", self.connect))

    def connect(self, host, timeout):
        test = self
        self.assertIn(timeout, range(1, 16))

        class Connection:
            def request(self, method, target, headers):
                test.assertEqual(method, "GET")
                url = urlsplit(target)
                test.assertFalse(url.netloc)
                test.assertTrue(url.path.startswith("/"))
                if host != "api.pinboard.in":
                    test.assertNotIn(TOKEN, target)
                test.calls.append((host, url.path, parse_qs(url.query), headers))

            def getresponse(self):
                value = test.responses.pop(0)
                if isinstance(value, Exception):
                    raise value
                self.status = value if type(value) is int else 200
                self.length = 0
                self.body = value if isinstance(value, bytes) else json.dumps(value).encode()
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

    def export(self, slug, *responses, label=LABEL, credential=TOKEN):
        self.responses = list(responses)
        count = personal.export(slug, self.folder, credential, label)
        self.assertEqual(self.responses, [])
        if not count:
            return []
        path = self.folder / f"{slug}.posfeed"
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        payload = path.read_bytes()
        for value in (TOKEN, LABEL, "excluded", credential):
            self.assertNotIn(value.encode(), payload)
        rows, (source, account) = publish.batch(payload)
        self.assertEqual(source, slug)
        self.assertRegex(account, "^[0-9a-f]{64}$")
        self.assertEqual(len(rows), count)
        return rows

    def test_posts_are_never_followed_and_pinboard_query_is_origin_bound(self):
        page = dict(posts=[POST, POST | dict(href="https://excluded@example.invalid/")])
        one, = self.export("linkhut", page)
        two, = self.export("pinboard", page | dict(user="reader"), credential="reader:" + TOKEN)
        self.assertEqual(one["text"], "https://example.invalid/page\nprose\nChapter 1")
        self.assertEqual(one["text"], two["text"])
        self.assertNotEqual(one["account"], two["account"])
        self.assertEqual(self.calls[0][0:2], ("api.ln.ht", "/v1/posts/recent"))
        self.assertEqual(self.calls[0][3]["Authorization"], "Bearer " + TOKEN)
        self.assertEqual(self.calls[1][:2], ("api.pinboard.in", "/v1/posts/recent"))
        self.assertEqual(self.calls[1][2], {"auth_token": ["reader:" + TOKEN], "format": ["json"], "count": ["50"]})
        self.assertNotIn("Authorization", self.calls[1][3])

    def test_pushbullet_only_self(self):
        page = dict(pushes=[PUSH] + [PUSH | {"title": "excluded"} | change for change in (
            dict(active=False), dict(type="file"), dict(direction="incoming"), dict(sender_iden="other"),
            dict(receiver_iden="other"), dict(encrypted=True))])
        one, = self.export("pushbullet", dict(iden="me"), page)
        self.assertEqual(one["timestamp"], DATE)
        self.assertEqual(self.calls[0][1], "/v2/users/me")
        self.assertEqual(self.calls[1][1], "/v2/pushes")
        self.assertEqual(self.calls[1][-1]["Access-Token"], TOKEN)

    def test_personal_share_only(self):
        share = dict(user_id=14, paid_share="2", owed_share="5.50")
        other = dict(user_id=4, paid_share="excluded")
        dinner = dict(id=6, description="Dinner", currency_code="USD", date=DATE, users=[share, other], details="excluded")
        page = dict(expenses=[dinner, dinner | dict(users=[other]), dinner | dict(deleted_at=DATE),
                              dinner | dict(users=[dict(user_id=14, paid_share="0.0", owed_share="0")])])
        one, = self.export("splitwise", dict(user=USER), page)
        self.assertEqual(one["text"], "Paid 2 USD\nMy share 5.50 USD")
        self.assertEqual(self.calls[1][1], "/api/v3.0/get_expenses")

    def test_eventbrite_user_scoped_orders(self):
        event = dict(id="24", name={"text": "Music"}, start=dict(utc=DATE))
        order = dict(id="26", created=DATE, status="placed", event_id="24", event=event, attendees=["excluded"])
        one, = self.export("eventbrite", USER, dict(orders=[order]))
        self.assertEqual(one["title"], "Music")
        self.assertIn(DATE, one["text"])
        self.assertEqual(self.calls[1][1:3], ("/v3/users/14/orders/", {"expand": ["event"]}))

    def test_exist_day_in_local_timezone_and_nulls(self):
        steps = dict(name="steps", template="steps", values=[dict(date="2026-02-05", value=0),
                                                             dict(date="2026-02-04", value=None)])
        page = dict(results=[steps, dict(name="excluded", values=["excluded"])])
        one, = self.export("exist", dict(username="user", timezone="Asia/Shanghai"), page)
        self.assertEqual(one["timestamp"], "2026-02-04T16:00:00Z")
        self.assertEqual(one["id"], "steps/2026-02-05")
        self.assertIn("Steps 0", one["text"])
        self.assertEqual(self.calls[1][2], {"days": ["7"], "attributes": ["steps,sleep,mood"]})
        self.assertEqual(self.calls[1][-1]["Authorization"], "Token " + TOKEN)

    def test_wakatime_no_private_profile_or_projects(self):
        day = dict(range=dict(start=DATE, date="2026-02-04"), grand_total=dict(total_seconds=1842.2),
                   projects=["excluded"], languages=[dict(name="Swift", total_seconds=900)])
        one, = self.export("wakatime", dict(data=[day]))
        self.assertEqual(one["text"], "1842 s\nSwift · 900 s")
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.calls[0][1:3], ("/api/v1/users/current/summaries", {"range": ["Last 7 Days"]}))

    def test_hugging_face_skips_org_and_other_users(self):
        group = dict(slug="demo/guides-" + "a" * 24, title="Guides", lastUpdated=DATE,
                     owner=dict(_id="mine", type="user"), items=[dict(type="model", id="sample", private="excluded")])
        page = [group, group | dict(owner=dict(_id="other", type="user")), group | dict(owner=dict(type="org"))]
        one, = self.export("huggingface", dict(id="mine", name="demo", type="user"), page)
        self.assertEqual(one["id"], "a" * 24)
        self.assertEqual(one["text"], "model · sample")
        self.assertEqual(self.calls[1][2]["owner"], ["demo"])

    def test_readwise_replay_rotation_and_distinct_aliases(self):
        page = dict(results=[HIGHLIGHT], next="https://excluded.invalid")
        one, = self.export("readwise", page)
        changed, = self.export("readwise", dict(results=[HIGHLIGHT | dict(note="Edited")]), credential="new-fake-token")
        self.assertEqual(one["id"], changed["id"])
        self.assertEqual(one["account"], changed["account"])
        self.assertIn("Edited", changed["text"])
        self.assertIn("#spring", one["text"])
        self.assertEqual(one["timestamp"], DATE)
        self.assertEqual(self.calls[0][-1]["Authorization"], "Token " + TOKEN)
        self.assertIn("updated__gt", self.calls[0][2])
        with self.assertRaises(publish.FeedError):
            self.export("readwise", page, label="another-account")
        self.folder /= "second"
        self.folder.mkdir()
        other, = self.export("readwise", page, label="another-account")
        self.assertNotEqual(other["account"], one["account"])

    def test_reader_excludes_feeds_and_non_articles(self):
        page = dict(results=[ARTICLE, ARTICLE | dict(location="feed"), ARTICLE | dict(category="email")])
        one, = self.export("readwisereader", page)
        self.assertIn("Tulips", one["text"])
        self.assertEqual(self.calls[0][1], "/api/v3/list/")
        self.assertEqual(self.calls[0][2]["category"], ["article"])
        self.assertIn("updatedAfter", self.calls[0][2])
        self.assertEqual(self.export("readwisereader", dict(results=[])), [])

    def test_error_response_redirect_revoke_and_credential_echo_never_publish(self):
        for bad in (301, 307, 401, 403, 429, 500, dict(error=TOKEN), TimeoutError(),
                    b'{"posts":[],"posts":[]}', b" " * (publish.MAX_BYTES + 1),
                    dict(posts=[POST, POST]), dict(posts=[POST | dict(extended=TOKEN)])):
            calls = len(self.calls)
            with self.assertRaises((ValueError, TimeoutError)):
                self.export("linkhut", bad)
            self.assertEqual(len(self.calls), calls + 1)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_invalid_grant_does_not_request_data(self):
        for slug in ("linkhut", "readwise", "readwisereader", "wakatime"):
            with self.assertRaises(ValueError):
                self.export(slug, label=None)
        for slug in personal.SERVICES:
            with self.assertRaises(ValueError):
                self.export(slug, credential="bad\nheader")
        self.assertFalse(self.calls)

    def test_flat_install_and_failure_message(self):
        for slug in personal.SERVICES:
            package = ROOT / "connectors" / slug
            manifest = json.loads((package / "connector.json").read_bytes())
            for name, digest in manifest["runtime"]["files"].items():
                data = (ROOT / name).read_bytes()
                self.assertEqual(sha256(data).hexdigest(), digest)
                (self.folder / Path(name).name).write_bytes(data)
        req = dict(id="linkhut", output=str(self.folder), token=TOKEN)
        result = subprocess.run([sys.executable, "-IB", str(self.folder / "collect.py")],
                                input=json.dumps(req).encode(), capture_output=True, timeout=8)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")
        self.assertEqual(result.stderr, b"The scheduled collection did not complete.\n")


if __name__ == "__main__":
    unittest.main()
