"""Verify ownership, quotas and atomic publication against offline service replies."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import importlib.util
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
sys.path[:0] = [str(HERE), str(SHARED / "snapshots"), str(SHARED / "cnnotes")]
import cases_cnnotes
import flomo_notes
import publish

# account_scope.py is a Mac packaging convention shared by unrelated readers.
SPEC = importlib.util.spec_from_file_location("cnnotes", SHARED / "cnnotes/account_scope.py")
reader = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(reader)
TOKEN = "fixture-secret-no-access"


class Reply(io.BytesIO):
    @property
    def length(self):
        return len(self.getvalue()) - self.tell()


class NoteTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.calls = []
        self.ex = cases_cnnotes.cases()
        self.profile, self.docs = (r[2] for r in self.ex["yuque"]["replies"])
        self.doc = self.docs["data"][0]
        self.page = self.ex["zhihu"]["replies"][0][2]
        self.post = self.page["Data"]["Items"][0]
        self.enterContext(patch.object(reader, "HTTPSConnection", self.connect))

    def connect(self, host, *, timeout):
        test = self
        test.assertTrue(0 < timeout <= 15)

        class Connection:
            def request(self, method, path, headers):
                test.assertEqual(method, "GET")
                test.assertNotIn(TOKEN, path)
                parts = urlsplit(path)
                test.assertFalse(parts.netloc)
                test.calls.append((host, parts.path, parse_qs(parts.query), headers))

            def getresponse(self):
                value = test.replies.pop(0)
                response = Reply(value if isinstance(value, bytes) else json.dumps(value).encode())
                response.status = value if type(value) is int else 200
                return response

            def close(self):
                pass

        return Connection()

    def export(self, slug, *replies, account=None, token=TOKEN):
        self.replies = list(replies)
        account = self.ex[slug]["job"]["account"] if account is None else account
        count = reader.export(slug, self.folder, token, account)
        self.assertFalse(self.replies)
        if count == 0:
            return []
        feed = self.folder / (slug + ".posfeed")
        self.assertEqual(feed.stat().st_mode & 0o777, 0o600)
        payload = feed.read_bytes()
        self.assertNotIn(token.encode(), payload)
        self.assertNotIn(b"excluded", payload)
        rows, (source, owner) = publish.batch(payload)
        self.assertEqual(len(rows), count)
        self.assertEqual(source, slug)
        self.assertRegex(owner, "^[a-f0-9]{64}$")
        return rows

    def test_yuque_explicit_book_editor_and_window(self):
        old = (datetime.now(timezone.utc) - timedelta(days=8)).isoformat()
        self.docs["data"].extend([dict(self.doc, id=9, content_updated_at=old),
                                  dict(self.doc, id=10, deleted_at=old),
                                  dict(self.doc, id=11, type="Sheet")])
        row, = self.export("yuque", self.profile, self.docs)
        self.assertEqual(row["id"], "1045")
        self.assertTrue(row["timestamp"].endswith("+00:00"))
        self.assertEqual([path for _, path, _, _ in self.calls], ["/api/v2/user", "/api/v2/repos/314/docs"])
        for host, _, _, headers in self.calls:
            self.assertEqual(host, "www.yuque.com")
            self.assertEqual(headers["X-Auth-Token"], TOKEN)
            self.assertNotIn("Authorization", headers)
        query = self.calls[1][2]
        self.assertEqual(query["deleted"], ["false"])
        self.assertEqual(query["limit"], ["100"])
        when = datetime.fromisoformat(query["changed_at_gte"][0])
        self.assertLess(abs((datetime.now(timezone.utc) - when).total_seconds() - 7 * 86400), 10)

    def test_yuque_wrong_book_or_incomplete_data_never_publishes(self):
        for change in (dict(book_id=23), dict(last_editor_id=None), dict(content_updated_at="2026-01-01")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.export("yuque", self.profile, dict(data=[self.doc, dict(self.doc, id=999, **change)]))
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_yuque_skip_foreign_and_title_update_in_place(self):
        self.assertEqual(self.export("yuque", dict(data=dict(id=921)), self.docs), [])
        first, = self.export("yuque", self.profile, self.docs)
        self.doc["title"] = "修订观鸟手册"
        second, = self.export("yuque", self.profile, self.docs, token="rotated-test-token")
        self.assertEqual(first["account"], second["account"])
        self.assertEqual(first["id"], second["id"])
        self.assertNotEqual(first["title"], second["title"])

    def test_zhihu_one_call_no_oauth_no_tracking(self):
        self.page["Data"]["Paging"] = dict(IsEnd=False, NextOffset="50", Totals=150)
        row, = self.export("zhihu", self.page)
        (host, path, params, headers), = self.calls
        self.assertEqual((host, path), ("developer.zhihu.com", "/api/v1/user/contents"))
        self.assertEqual(params, dict(ContentType=["all"], Limit=["50"], Offset=["0"],
                                      SortField=["ts"], SortOrder=["desc"]))
        self.assertEqual(headers["Authorization"], "Bearer " + TOKEN)
        self.assertTrue(headers["X-Request-Timestamp"].isdigit())
        self.assertNotIn("X-OAuth-Token", headers)
        self.assertEqual(row["id"], "answer-1234")
        self.assertNotIn("fixture-birdwatcher", json.dumps(row))
        self.assertIn("https://www.zhihu.com/answer/1234", row["text"])
        self.post.update(Url="https://www.zhihu.com/question/56/answer/1234", Title="修改标题")
        changed, = self.export("zhihu", self.page, token="rotated-test-token")
        self.assertEqual(row["id"], changed["id"])
        self.assertEqual(row["account"], changed["account"])
        self.assertNotEqual(row["title"], changed["title"])

    def test_zhihu_distinct_content_kinds_and_account_labels(self):
        self.page["Data"]["Items"].extend([
            dict(self.post, ContentType=kind, Url="https://" + link)
            for kind, link in [("question", "www.zhihu.com/question/1234"),
                               ("article", "zhuanlan.zhihu.com/p/1234"),
                               ("pin", "www.zhihu.com/pin/1234"), ("zvideo", "www.zhihu.com/zvideo/1234")]])
        rows = self.export("zhihu", self.page)
        self.assertEqual(len({row["id"] for row in rows}), 5)
        (self.folder / "zhihu.posfeed").unlink()
        other = self.export("zhihu", self.page, account="another-account")
        self.assertNotEqual(rows[0]["account"], other[0]["account"])

    def test_zhihu_quota_and_auth_errors_inside_http_success(self):
        for code in [20001, 30001, 30002, False]:
            with self.subTest(code=code), self.assertRaises(ValueError):
                self.export("zhihu", dict(self.page, Code=code))
        self.assertEqual(len(self.calls), 4)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_unknown_links_secrets_and_duplicates_preserve_previous_file(self):
        self.export("zhihu", self.page)
        feed = self.folder / "zhihu.posfeed"
        original = feed.read_bytes()
        for bad in [dict(self.post, Url="https://www.zhihu.com@elsewhere.invalid/answer/458"),
                    dict(self.post, Url="https://www.zhihu.com/answer/458", Summary=TOKEN),
                    self.post]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.export("zhihu", dict(Code=0, Data=dict(Items=[self.post, bad])))
            self.assertEqual(feed.read_bytes(), original)

    def test_empty_denied_bad_json_do_not_write(self):
        self.assertEqual(self.export("yuque", self.profile, dict(data=[])), [])
        self.assertEqual(self.export("zhihu", dict(Code=0, Data=dict(Items=[]))), [])
        for value in [301, 403, 429, 500, b'{"Code":0,"Code":123}', b'{{']:
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.export("yuque", self.profile, value)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_reject_invalid_grants_before_network(self):
        for slug, label in [("yuque", "1/2"), ("yuque", "0"), ("yuque", "2?limit=100"),
                            ("zhihu", " "), ("zhihu", "label\r\n")]:
            with self.subTest(label=label), self.assertRaises(ValueError):
                self.export(slug, account=label)
        with self.assertRaises(ValueError):
            self.export("zhihu", token="bad\r\ntoken")
        self.assertFalse(self.calls)


class FlomoTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.calls = []
        responses = cases_cnnotes.cases()["flomo"]["replies"]
        self.hello, _, self.tools, self.results = [r[2] for r in responses]
        self.notes = json.loads(self.results["result"]["content"][0]["text"])["memos"]
        self.enterContext(patch.object(flomo_notes, "HTTPSConnection", self.connect))

    def connect(self, host, timeout):
        test = self
        self.assertEqual(host, "flomoapp.com")
        self.assertTrue(0 < timeout <= 15)

        class Connection:
            def request(self, method, path, body, headers):
                test.assertEqual((method, path), ("POST", "/mcp"))
                test.assertEqual(headers["Authorization"], "Bearer " + TOKEN)
                test.assertNotIn(TOKEN.encode(), body)
                payload = json.loads(body)
                if payload["method"] == "initialize":
                    test.assertNotIn("Mcp-Session-Id", headers)
                else:
                    test.assertEqual(headers["Mcp-Session-Id"], "fixture-session")
                    test.assertEqual(headers["MCP-Protocol-Version"], "2025-06-18")
                test.calls.append(payload)

            def getresponse(self):
                value = test.replies.pop(0)
                headers = {"content-type": "application/json"}
                if test.calls[-1]["method"] == "initialize":
                    headers["mcp-session-id"] = "fixture-session"
                if isinstance(value, bytes):
                    headers["content-type"] = "text/event-stream"
                    reply = Reply(value)
                else:
                    reply = Reply(json.dumps(value).encode() if value else b"")
                reply.getheader = lambda key, default=None: headers.get(key.lower(), default)
                reply.status = 202 if value is None else 200
                return reply

            def close(self):
                pass

        return Connection()

    def export(self, *replies):
        self.replies = list(replies)
        count = reader.export("flomo", self.folder, TOKEN, "owner-a")
        self.assertFalse(self.replies)
        if count:
            data = (self.folder / "flomo.posfeed").read_bytes()
            for secret in (b"excluded", b"fixture-session", TOKEN.encode(), b"owner-a"):
                self.assertNotIn(secret, data)
            return publish.batch(data)[0]
        return []

    def test_session_and_only_supported_search(self):
        row, = self.export(self.hello, None, self.tools, self.results)
        self.assertEqual(row["id"], "fixture_note_1")
        self.assertEqual(row["text"], "观察溪边的白鹭")
        self.assertEqual([req["method"] for req in self.calls],
                         ["initialize", "notifications/initialized", "tools/list", "tools/call"])
        self.assertNotIn("id", self.calls[1])
        search = self.calls[-1]["params"]
        self.assertEqual(search["name"], "memo_search")
        args = search["arguments"]
        self.assertEqual(args["limit"], 20)
        self.assertEqual(datetime.fromisoformat(args["end_date"]) - datetime.fromisoformat(args["start_date"]),
                         timedelta(days=6))

    def test_structured_response_over_sse_and_edited_note(self):
        self.notes[0]["content"] = "修订后的观察记录"
        self.results["result"] = {"structuredContent": {"data": self.notes}}
        wire = b': keepalive\n\nevent: message\ndata: ' + json.dumps(self.results).encode() + b'\r\n\r\n'
        row, = self.export(self.hello, None, self.tools, wire)
        self.assertEqual((row["id"], row["text"]), ("fixture_note_1", "修订后的观察记录"))

    def test_no_fallback_to_unknown_or_write_tools(self):
        tool, = self.tools["result"]["tools"]
        tool["name"] = "memo_create"
        with self.assertRaises(ValueError):
            self.export(self.hello, None, self.tools)
        tool["name"] = "memo_search"
        tool["inputSchema"]["required"] = ["unrecognized"]
        with self.assertRaises(ValueError):
            self.export(self.hello, None, self.tools)
        self.assertNotIn("tools/call", [c["method"] for c in self.calls])

    def test_no_partial_result_on_incomplete_or_invalid_reply(self):
        for value in [dict(content=[dict(type="text", text="Unexpected plain text")]),
                      dict(isError=True, structuredContent={"memos": self.notes}),
                      dict(structuredContent={"memos": self.notes + [dict(self.notes[0], slug=None)]}),
                      dict(structuredContent={"memos": self.notes + [dict(self.notes[0], slug="second",
                                                                         content="fixture-session")]}),
                      dict(structuredContent={"memos": self.notes * 21})]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.export(self.hello, None, self.tools, dict(self.results, result=value))
        self.assertFalse(list(self.folder.iterdir()))

    def test_skip_old_or_removed_and_refuse_mismatched_reply(self):
        outside = (datetime.now(timezone.utc) - timedelta(days=10)).isoformat()
        self.results["result"] = {"structuredContent": {"memos": [
            dict(self.notes[0], created_at=outside), dict(self.notes[0], deleted_at=outside)]}}
        self.assertEqual(self.export(self.hello, None, self.tools, self.results), [])
        with self.assertRaises(ValueError):
            self.export(self.hello, None, self.tools, dict(self.results, id="another"))
        with self.assertRaises(ValueError):
            self.export(dict(self.hello, error={"code": -123}))
        self.assertFalse(list(self.folder.iterdir()))
