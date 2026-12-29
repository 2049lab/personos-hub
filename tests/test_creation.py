"""Check publishing API scopes, owner boundaries and snapshots without network access."""
from __future__ import annotations

import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent / "shared"
sys.path[:0] = [str(HERE), str(SHARED / "snapshots"), str(SHARED / "creation")]
import cases_creation
import creation
import publish

TOKEN = "personal-test-token"


class Response(io.BytesIO):
    @property
    def length(self):
        return len(self.getvalue()) - self.tell()


class CreationTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.calls = []
        self.examples = cases_creation.cases()
        self.enterContext(patch.object(creation, "HTTPSConnection", self.connect))

    def connect(self, host, timeout):
        test = self
        self.assertTrue(0 < timeout <= 15)

        class Connection:
            def request(self, method, target, headers):
                test.assertEqual(method, "GET")
                test.assertNotIn(TOKEN, target)
                parsed = urlsplit(target)
                test.assertFalse(parsed.netloc)
                test.calls.append((host, parsed.path, parse_qs(parsed.query), headers))

            def getresponse(self):
                value = test.replies.pop(0)
                body = value if isinstance(value, bytes) else json.dumps(value).encode()
                response = Response(body)
                response.status = value if type(value) is int else 200
                return response

            def close(self):
                pass

        return Connection()

    def data(self, slug):
        return [body for _, _, body in self.examples[slug]["replies"]]

    def export(self, slug, *replies):
        self.replies = list(replies)
        count = creation.export(slug, self.folder, TOKEN)
        self.assertFalse(self.replies)
        if count == 0:
            return []
        output = self.folder / f"{slug}.posfeed"
        self.assertEqual(output.stat().st_mode & 0o777, 0o600)
        data = output.read_bytes()
        self.assertNotIn(TOKEN.encode(), data)
        self.assertNotIn(b"excluded", data)
        rows, (source, label) = publish.batch(data)
        self.assertEqual(source, slug)
        self.assertRegex(label, "^[a-f0-9]{64}$")
        self.assertEqual(count, len(rows))
        return rows

    def test_forems_published_owner_and_tags(self):
        profile, articles = self.data("devto")
        item = articles[0]
        extra = item | dict(id=2, title="excluded")
        rows = self.export("devto", profile, [
            item | dict(body_markdown="excluded", canonical_url="https://excluded.invalid"),
            extra | dict(user=dict(username="other")),
            extra | dict(user=dict(username="garden", id=777)),
            extra | dict(published=False), extra | dict(published_at=None)])
        self.assertEqual(len(rows), 1)
        self.assertIn("#python", rows[0]["text"])
        self.assertEqual(self.calls[1][:2], ("dev.to", "/api/articles/me/published"))
        self.assertEqual(self.calls[0][3]["api-key"], TOKEN)
        self.assertEqual(self.calls[1][3]["Accept"], "application/vnd.forem.api-v1+json")
        self.assertNotIn("Authorization", self.calls[0][3])
        self.assertEqual(rows, self.export("devto", profile, [item | dict(tag_list="iot, python")]))

    def test_original_public_posts_only(self):
        profile, posts = self.data("mastodon")
        item = posts[0]
        item["content"] = '<p>Garden <strong>update</strong></p><p><a href="https://excluded.invalid">Details</a></p>'
        item["media_attachments"] = [dict(description="excluded")]
        extra = item | dict(content="excluded", id="402")
        batch = [item] + [extra | changes for changes in (
            dict(account=dict(id="333")), dict(visibility="private"), dict(visibility="direct"),
            dict(visibility="unlisted"), dict(in_reply_to_id="2"), dict(in_reply_to_account_id="2"),
            dict(quote={}), dict(reblog={}), dict(sensitive=True), dict(spoiler_text="CW"), dict(content=""),
        )]
        row, = self.export("mastodon", profile, batch)
        self.assertEqual(row["text"], "Garden update Details")
        host, path, args, headers = self.calls[1]
        self.assertEqual((host, path), ("mastodon.social", "/api/v1/accounts/301/statuses"))
        self.assertEqual(args, dict(limit=["40"], exclude_reblogs=["true"], exclude_replies=["true"]))
        self.assertEqual(self.calls[0][3]["Authorization"], "Bearer " + TOKEN)
        self.assertNotIn("Authorization", headers)

    def test_wordpress_site_scope_sensitive_posts_and_ids(self):
        profile, posts = self.data("wordpress")
        item = posts["posts"][0]
        item.update(content="excluded", author=dict(ID=501, email="excluded"))
        extra = item | dict(ID=702, title="excluded")
        batch = [item] + [extra | changes for changes in (
            dict(site_ID=602), dict(type="page"), dict(status="draft"), dict(status="private"),
            dict(has_password=True), dict(author=dict(ID=999)), dict(has_password=None))]
        row, = self.export("wordpress", profile, dict(posts=batch))
        self.assertIn("Basil & thyme", row["text"])
        host, path, args, headers = self.calls[1]
        self.assertEqual((host, path), ("public-api.wordpress.com", "/rest/v1.1/me/posts"))
        self.assertEqual((args["sites"], args["author"]), (["601"], ["501"]))
        self.assertNotIn("content", args["fields"][0])
        self.assertEqual(headers["Authorization"], "Bearer " + TOKEN)
        rows = self.export("wordpress", dict(ID=501), dict(posts=[item, item | dict(site_ID=602)]))
        self.assertEqual(len({r["id"] for r in rows}), 2)

    def test_empty_denied_malformed_and_oversized(self):
        for slug in self.examples:
            owner, _ = self.data(slug)
            self.assertEqual(self.export(slug, owner, dict(posts=[]) if slug == "wordpress" else []), [])
            for error in [302, 401, 429, 500, b'{"id":1,"id":2}', b"{}", b"x" * (publish.MAX_BYTES + 1)]:
                with self.subTest(slug=slug, response=type(error)), self.assertRaises((ValueError, KeyError)):
                    self.export(slug, error)
        self.assertFalse(list(self.folder.glob("*.posfeed")))

    def test_bad_owner_cannot_redirect_and_failed_passes_do_not_replace_snapshot(self):
        profile, posts = self.data("mastodon")
        self.export("mastodon", profile, posts)
        original = (self.folder / "mastodon.posfeed").read_bytes()
        self.calls.clear()
        with self.assertRaises(ValueError):
            self.export("mastodon", dict(id="../excluded"))
        self.assertEqual(len(self.calls), 1)
        for replies in [
            (profile, 403), (profile, posts * 41), (profile, [posts[0] | dict(content=TOKEN)]),
            (dict(id=888), [posts[0] | dict(account=dict(id=888))]), (profile, posts * 2),
        ]:
            with self.assertRaises(ValueError):
                self.export("mastodon", *replies)
            self.assertEqual((self.folder / "mastodon.posfeed").read_bytes(), original)

    def test_no_invalid_token_or_arbitrary_host(self):
        for slug, token in (("devto", ""), ("wordpress", "secret\nInjected"), ("unknown", TOKEN)):
            with self.assertRaises(ValueError):
                creation.export(slug, self.folder, token)
        self.assertFalse(self.calls)
