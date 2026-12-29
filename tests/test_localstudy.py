"""Exercise notebook scope, defensive loopback request handling and vault boundaries offline."""
from __future__ import annotations

import importlib.util
from io import BytesIO
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
TOKEN = "fixture-token-839+/"


def study_module(name):
    spec = importlib.util.spec_from_file_location("localstudy_" + name, ROOT / "shared/localstudy" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


original = sys.path[:]
try:
    sys.path[:0] = [str(ROOT / "shared/snapshots"), str(ROOT / "tests")]
    from cases_localstudy import cases
    account = study_module("account_scope")
    directory = study_module("directory_scope")
    worker = study_module("collect")
finally:
    sys.path[:] = original


class LocalStudyTest(unittest.TestCase):
    def setUp(self):
        self.data = cases()
        self.calls = []

    def read(self, source, token=TOKEN, status=200, truncated=False):
        test = self
        example = self.data[source]
        responses = iter(example["replies"])

        class Connection:
            def __init__(self, host, port, *, timeout):
                self.origin = f"{host}:{port}"
                test.assertGreater(timeout, 0)

            def request(self, method, path, *, body, headers):
                host, expected, data = next(responses)
                test.assertEqual(self.origin, host)
                test.assertTrue((method + " " + path).startswith(expected))
                test.calls.append((path, headers, json.loads(body) if body else None))
                self.response = BytesIO(data.encode() if isinstance(data, str) else json.dumps(data).encode())
                self.response.status = status
                self.response.length = 1 if truncated else 0

            def getresponse(self):
                return self.response

            def close(self):
                self.response.close()

        with patch.object(account.client, "HTTPConnection", Connection):
            selector = example["job"]["account"]
            return account.read_notebook(source, selector, token)

    def test_no_redirects_truncation_or_empty_selection(self):
        for source in ("siyuan", "joplin", "anki"):
            for options in (dict(status=302), dict(truncated=True)):
                with self.subTest(source=source, options=options), self.assertRaises(ValueError):
                    self.read(source, **options)
            self.assertRaises(ValueError, account.read_notebook, source, "", TOKEN)
            if source != "anki":
                self.assertRaises(ValueError, account.read_notebook, source, "Book", "")
        self.assertEqual(len(self.calls), 6)

    def test_siyuan_read_only_and_stable_ids(self):
        box, rows = self.read("siyuan")
        for _, headers, body in self.calls:
            self.assertEqual(headers["Authorization"], "Token " + TOKEN)
            if "stmt" in body:
                self.assertEqual(body["mode"], "readonly")
                self.assertTrue(body["stmt"].startswith("SELECT "))
                self.assertIn(f"box='{box}'", body["stmt"])
                self.assertNotIn("Birds", body["stmt"])
        self.data["siyuan"]["job"]["account"] = box
        self.assertEqual(self.read("siyuan", "new-credential"), (box, rows))
        self.data["siyuan"]["replies"][-1][2]["data"][0]["box"] = "changed"
        self.assertRaises(ValueError, self.read, "siyuan")

    def test_siyuan_denies_closed_duplicate_invalid_or_foreign_documents(self):
        for option in ("closed", "duplicate", "untrusted_id", "foreign", "wrong_block", "error"):
            with self.subTest(option=option):
                self.data = cases()
                first, docs, block, _ = [value for _, _, value in self.data["siyuan"]["replies"]]
                books = first["data"]["notebooks"]
                if option == "closed":
                    books[0]["closed"] = True
                elif option == "duplicate":
                    books.append(dict(books[0], id="20251213141516-diffbox"))
                elif option == "untrusted_id":
                    books[0]["id"] = "not a notebook id"
                elif option == "foreign":
                    docs["data"][0]["box"] = "20251213141516-diffbox"
                elif option == "wrong_block":
                    block["data"]["id"] = "20251213141516-diffdoc"
                else:
                    block["code"] = -1
                self.assertRaises(ValueError, self.read, "siyuan")

    def test_joplin_ping_before_token_and_encoded_queries(self):
        replies = self.data["joplin"]["replies"]
        first = replies[0]
        replies[0] = (*first[:2], "another app")
        self.assertRaises(ValueError, self.read, "joplin")
        self.assertEqual(len(self.calls), 1)
        self.assertNotIn(TOKEN, repr(self.calls))
        replies[0] = first
        self.calls.clear()
        owner, rows = self.read("joplin")
        self.assertIn(owner, self.calls[-1][0])
        for path, headers, body in self.calls[1:]:
            self.assertIsNone(body)
            self.assertEqual(parse_qs(urlsplit(path).query)["token"], [TOKEN])
            self.assertNotIn("Authorization", headers)
        self.assertIn("Completed ", rows[0][2])

    def test_joplin_checks_all_pages_before_using_name(self):
        replies = self.data["joplin"]["replies"]
        host, route, page = replies[1]
        page["has_more"] = True
        duplicate = dict(page["items"][0], id="c" * 32)
        replies.insert(2, (host, route, dict(items=[duplicate], has_more=False)))
        self.assertRaises(ValueError, self.read, "joplin")
        self.assertIn("page=2", self.calls[2][0])
        self.data["joplin"]["job"]["account"] = "a" * 32
        self.assertEqual(len(self.read("joplin")[1]), 1)

    def test_joplin_excludes_protected_notes_and_foreign_parents(self):
        replies = self.data["joplin"]["replies"]
        notes = replies[-1][2]["items"]
        for flag in ("encryption_applied", "is_shared", "share_id", "is_locked", "is_conflict", "deleted_time"):
            notes.append(dict(notes[0], **{flag: 1}))
        notes.append(dict(notes[0], body="The content of this note is locked"))
        self.assertEqual(len(self.read("joplin")[1]), 1)
        notes[0]["parent_id"] = "c" * 32
        self.assertRaises(ValueError, self.read, "joplin")
        replies[1][2]["items"][0]["is_shared"] = 1
        self.calls.clear()
        self.assertRaises(ValueError, self.read, "joplin")
        self.assertEqual(len(self.calls), 2)

    def test_anki_exact_numeric_deck_and_read_only_actions(self):
        owner, rows = self.read("anki")
        bodies = [call[2] for call in self.calls]
        self.assertEqual([body["action"] for body in bodies],
                         ["getActiveProfile", "deckNamesAndIds", "findCards", "cardsInfo",
                          "getReviewsOfCards", "getActiveProfile", "deckNamesAndIds"])
        self.assertTrue(all(body["key"] == TOKEN and body["version"] == 6 for body in bodies))
        self.assertEqual(bodies[2]["params"]["query"], "did:23 rated:7")
        self.assertNotIn("mp3", rows[0][2])
        self.calls.clear()
        self.assertEqual(self.read("anki", ""), (owner, rows))
        self.assertTrue(all("key" not in body for _, _, body in self.calls))

    def test_anki_rejects_profile_and_deck_changes_or_denied_api(self):
        for kind in ("profile", "deck", "foreign_card", "denied"):
            with self.subTest(kind=kind):
                self.data = cases()
                replies = [item for _, _, item in self.data["anki"]["replies"]]
                if kind == "profile":
                    replies[-2]["result"] = "Other"
                elif kind == "deck":
                    replies[-1]["result"] = {}
                elif kind == "foreign_card":
                    replies[3]["result"][0]["deckName"] += "::child"
                else:
                    replies[0]["error"] = "denied"
                self.assertRaises(ValueError, self.read, "anki")

    def test_anki_bounds_active_decks_by_modification_time(self):
        replies = self.data["anki"]["replies"]
        replies[2][2]["result"] = list(range(1, 102))
        host, route, reply = replies[3]
        card = reply["result"][0]
        reply["result"] = [dict(card, cardId=i) for i in range(2, 102)]
        history = replies[4][2]["result"]
        history.update({str(i): [] for i in range(2, 102) if i != 31})
        times = [dict(cardId=i, mod=1700000000 + i) for i in range(1, 102)]
        replies.insert(3, (host, route, dict(error=None, result=times)))
        self.assertEqual(len(self.read("anki")[1]), 1)
        self.assertEqual(self.calls[3][2]["action"], "cardsModTime")
        self.assertEqual(self.calls[4][2]["params"]["cards"], list(range(101, 1, -1)))

    def test_anki_review_window_and_non_ratings(self):
        history = self.data["anki"]["replies"][4][2]["result"]["31"]
        now = history[0]["id"]
        history.extend([dict(id=now - 8 * 86400000, ease=4), dict(id=now - 5000, ease=0),
                        dict(id=now + 86400000, ease=1), dict(id=now - 1000, ease=2)])
        rows = self.read("anki")[1]
        self.assertEqual([row[0] for row in rows], [str(now), str(now - 1000)])
        self.assertIn("Hard", rows[1][2])

    def test_no_raw_account_or_returned_credential_in_snapshot(self):
        owner, rows = self.read("anki")
        data = worker.snapshot("anki", owner, rows, TOKEN)
        self.assertNotIn(b"Learner", data)
        self.assertNotIn(TOKEN.encode(), data)
        self.assertRaises(ValueError, worker.snapshot, "anki", owner, rows, "Nearest star")


class VaultTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.vault = self.base / "Selected"
        self.vault.mkdir()
        for path, value in cases()["obsidian"]["directory"].items():
            target = self.vault / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(value)

    def test_visible_ordinary_notes_only_and_stable_on_edit(self):
        outside = self.base / "Outside"
        outside.mkdir()
        secret = outside / "private.md"
        secret.write_text("Excluded text")
        (self.vault / "jump").symlink_to(outside)
        (self.vault / "link.md").symlink_to(secret)
        os.link(secret, self.vault / "hard.md")
        os.mkfifo(self.vault / "pipe.md")
        for name in ["node_modules/sub.md", ".trash/old.md", ".hidden.md", "Sky/file.pdf"]:
            target = self.vault / name
            target.parent.mkdir(exist_ok=True)
            target.write_text("Excluded text")
        (self.vault / "large.md").write_bytes(b"x" * (directory.MAX_NOTE_BYTES + 1))
        (self.vault / "binary.md").write_bytes(b"\xff\xff")
        owner, rows = directory.read_vault(self.vault)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][2], "---\ntags: [sky]\n---\n- [ ] [[Comet]]")
        feed = worker.snapshot("obsidian", owner, rows, "")
        self.assertNotIn(str(self.base).encode(), feed)
        self.assertNotIn(b"Excluded", feed)
        (self.vault / "Sky/Plan.md").write_text("Updated note")
        after, updated = directory.read_vault(self.vault)
        self.assertEqual((owner, rows[0][0]), (after, updated[0][0]))
        self.assertEqual(updated[0][2], "Updated note")

    def test_no_missing_marker_symlinked_roots_or_parent_traversal(self):
        link = self.base / "Alias"
        link.symlink_to(self.vault)
        for item in (link, self.base, self.vault / ".." / "Selected", "Selected", "/"):
            with self.subTest(item=item), self.assertRaises((ValueError, OSError)):
                directory.read_vault(item)
        (self.vault / ".obsidian").rename(self.base / "config")
        (self.vault / ".obsidian").symlink_to(self.base / "config")
        self.assertRaises(OSError, directory.read_vault, self.vault)

    def test_swap_after_scan_cannot_redirect_file_open(self):
        original = directory.recent_notes

        def swapped(root):
            selected = original(root)
            (self.vault / "Sky").rename(self.base / "Sky")
            (self.vault / "Sky").symlink_to(self.base / "Sky")
            return selected

        with patch.object(directory, "recent_notes", swapped):
            self.assertRaises(OSError, directory.read_vault, self.vault)

    def test_newest_window_first(self):
        for i in range(102):
            path = self.vault / f"Note-{i}.md"
            path.write_text(str(i))
            os.utime(path, (1700000000 + i, 1700000000 + i))
        _, rows = directory.read_vault(self.vault)
        self.assertEqual(len(rows), 100)
        self.assertEqual(rows[1][1], "Note-101")
        self.assertNotIn("Note-0", [entry[1] for entry in rows])
