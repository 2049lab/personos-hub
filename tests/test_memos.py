"""Validate Memos 26.11.3 identity, ownership, paging and update semantics offline."""
from datetime import datetime, timedelta, timezone
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("memos_reader", ROOT / "connectors/memos/account_scope.py")
memos = importlib.util.module_from_spec(spec)
spec.loader.exec_module(memos)
original = sys.path[:]
try:
    sys.path[:0] = [str(ROOT / "shared/instances"), str(ROOT / "shared/snapshots")]
    import endpoint
finally:
    sys.path[:] = original

NOW = datetime(2026, 5, 6, 16, 30, tzinfo=timezone.utc)
OWNER = "users/river"
USER = dict(user=dict(name=OWNER, username="river", state="NORMAL", email="hidden"))
NOTE = dict(creator=OWNER, name="memos/walk-42", state="NORMAL", visibility="PRIVATE",
            content="# 春日\n河边散步。", updateTime="2026-05-06T16:00:00+08:00", attachments=[dict(name="hidden")],
            relations=[dict(relatedMemo=dict(snippet="hidden"))], location=dict(placeholder="hidden"))


class MemosTest(unittest.TestCase):
    def test_page_query_and_content(self):
        next_item = dict(NOTE, name="memos/arrive", content="Second", updateTime=NOW.isoformat())
        get = Mock(side_effect=[USER, dict(memos=[NOTE], nextPageToken="opaque+/=="),
                                dict(memos=[NOTE, next_item]), USER])
        owner, rows = memos.read(get, "", NOW)
        self.assertEqual(owner, OWNER)
        self.assertEqual([x.args[0] for x in get.call_args_list],
                         ["/api/auth/me", "/api/memos", "/api/memos", "/api/auth/me"])
        query = get.call_args_list[1].args[1]
        self.assertNotIn("pageToken", query)
        self.assertEqual(query["state"], "NORMAL")
        self.assertEqual(get.call_args_list[2].args[1], dict(query, pageToken="opaque+/=="))
        self.assertIn('creator == "users/river" && parent == null && space == null', query["filter"])
        self.assertIn(f'updated_ts >= timestamp({int((NOW-timedelta(days=14)).timestamp())})', query["filter"])
        self.assertIn(f'updated_ts <= timestamp({int(NOW.timestamp())})', query["filter"])
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0], dict(id="memos/walk-42", title="春日", text=NOTE["content"],
                                       timestamp="2026-05-06T08:00:00+00:00"))
        self.assertNotIn("hidden", json.dumps(rows))

    def test_unrelated_space_comment_archived_and_outside_window(self):
        variants = [dict(creator="users/different"), dict(parent="memos/original"),
                    dict(space="spaces/group"), dict(visibility="SPACE"), dict(state="ARCHIVED"),
                    dict(content=" "), dict(updateTime=(NOW - timedelta(days=15)).isoformat()),
                    dict(updateTime=(NOW + timedelta(minutes=1)).isoformat())]
        get = Mock(side_effect=[USER, dict(memos=[NOTE | patch_items for patch_items in variants]), USER])
        self.assertEqual(memos.read(get, "", NOW), (OWNER, []))

    def test_empty_and_legacy_username(self):
        name = "river_old@example.invalid"
        owner = "users/" + name
        account = dict(user=dict(name=owner, username=name, state="NORMAL"))
        get = Mock(side_effect=[account, dict(memos=[]), account])
        self.assertEqual(memos.read(get, "", NOW), (owner, []))

    def test_bad_identity_and_account_change(self):
        for user in (dict(), dict(USER["user"], state="ARCHIVED"), dict(USER["user"], name="users/another"),
                     dict(USER["user"], name='users/a" || true', username='a" || true')):
            get = Mock(return_value=dict(user=user))
            with self.subTest(user=user), self.assertRaises(ValueError):
                memos.read(get, "", NOW)
            self.assertEqual(get.call_count, 1)
        other = dict(user=dict(state="NORMAL", name="users/other", username="other"))
        with self.assertRaises(ValueError):
            memos.read(Mock(side_effect=[USER, dict(memos=[NOTE]), other]), "", NOW)
        get = Mock()
        with self.assertRaises(ValueError):
            memos.read(get, "users/other", NOW)
        get.assert_not_called()

    def test_incomplete_pages_and_conflicts(self):
        page = dict(memos=[NOTE], nextPageToken="next")
        for pages in ([page, page], [page, dict(memos=[dict(NOTE, content="Changed")])],
                      [dict(memos=[NOTE], nextPageToken=None)], [dict(memos=[NOTE] * 51)],
                      [dict(memos=[], nextPageToken=str(i)) for i in range(memos.MAX_PAGES)]):
            with self.assertRaises(ValueError):
                memos.read(Mock(side_effect=[USER, *pages]), "", NOW)

    def test_malformed_records(self):
        for changes in (dict(updateTime="2026-05-06T12:00:00"), dict(name="memos/../path"),
                        dict(creator=None), dict(content={"unexpected": "data"})):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                memos.read(Mock(side_effect=[USER, dict(memos=[NOTE | changes])]), "", NOW)

    def test_updated_body_keeps_identity_and_failed_second_page_preserves_feed(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(endpoint, "reader") as reader:
            directory = Path(tmp).resolve()
            job = dict(id="memos", output=str(directory), account="https://memos.example.org", token="test-only")
            path = directory / "memos.posfeed"
            note = dict(NOTE, updateTime=(datetime.now(timezone.utc) - timedelta(hours=1)).isoformat())
            reader.return_value = Mock(side_effect=[USER, dict(memos=[note]), USER])
            endpoint.run(job, memos)
            first = json.loads(path.read_bytes())[0]
            reader.return_value = Mock(side_effect=[USER, dict(memos=[dict(note, content="Revised")]), USER])
            endpoint.run(job, memos)
            successful = path.read_bytes()
            second = json.loads(successful)[0]
            self.assertEqual((first["id"], first["account"]), (second["id"], second["account"]))
            self.assertEqual(second["text"], "Revised")
            self.assertNotIn(b"users/", successful)
            reader.return_value = Mock(side_effect=[USER, dict(memos=[note], nextPageToken="more"), ValueError()])
            with self.assertRaises(ValueError):
                endpoint.run(job, memos)
            self.assertEqual(path.read_bytes(), successful)


if __name__ == "__main__":
    unittest.main()
