"""Exercise the installed Gmail worker with a synthetic mailbox and explicit host commits."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest import TestCase, main, mock
from urllib.parse import parse_qs, urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cases_google import cases
from test_worker_contract import stage
from publish import batch

ADDRESS = "garden@example.invalid"
NOW = 1775001000
DAY = 86400


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def added(key, labels=("INBOX",)):
    message = dict(id=key)
    if labels is not None:
        message["labelIds"] = list(labels)
    return dict(message=message)


def labeled(key):
    return dict(message=dict(id=key), labelIds=["INBOX"])


class Mailbox:
    def __init__(self):
        self.now = NOW
        self.head = 100
        self.messages = {}
        self.changes = []
        self.calls = []
        self.metadata_only = False
        self.switch = False
        self.expired = set()
        self.fail = {}
        self.profiles = 0

    def add(self, key, received=NOW, labels=("INBOX",)):
        self.messages[key] = dict(id=key, internalDate=str(received * 1000), labelIds=list(labels),
                                  payload=dict(headers=[dict(name="Subject", value="Water " + key),
                                                        dict(name="From", value="River")]))
        return added(key, labels)

    def change(self, **fields):
        self.head += 3
        self.changes.append(dict(id=str(self.head), **fields))

    def page(self, result, name, values, params):
        index = int(params.get("pageToken", "0"))
        end = index + params["maxResults"]
        if values:
            result[name] = values[index:end]
        if end < len(values):
            result["nextPageToken"] = str(end)
        return result

    def reply(self, method, params):
        if method == "getProfile":
            self.profiles += 1
            account = "other@example.invalid" if self.switch and self.profiles % 2 == 0 else ADDRESS
            return dict(emailAddress=account, historyId=str(self.head))
        if params["userId"] != ADDRESS:
            raise AssertionError("Gmail request not pinned to the verified account")
        if method == "messages list":
            if params["labelIds"] != ["INBOX"] or params["includeSpamTrash"]:
                raise AssertionError("Expected only inbox mail")
            if self.metadata_only and "q" in params:
                return dict(error=dict(code=403, message="Metadata scope does not support 'q' parameter"))
            values = [dict(id=k) for k, msg in self.messages.items() if "INBOX" in msg["labelIds"]]
            if "q" in params:
                start, end = (int(field.split(":")[1]) for field in params["q"].split())
                values = [v for v in values if start < int(self.messages[v["id"]]["internalDate"]) // 1000 < end]
            return self.page(dict(resultSizeEstimate=len(values)), "messages", values, params)
        if method == "history list":
            if params["startHistoryId"] in self.expired:
                return dict(error=dict(code=404))
            changes = [item for item in self.changes if int(item["id"]) > int(params["startHistoryId"])]
            return self.page(dict(historyId=str(self.head)), "history", changes, params)
        if method != "messages get":
            raise AssertionError("Unexpected Gmail method")
        key = params["id"]
        if key in self.fail or key not in self.messages:
            return dict(error=dict(code=self.fail.get(key, 404)))
        data = self.messages[key]
        if params["format"] == "minimal":
            return dict(id=key, labelIds=data["labelIds"])
        if (params["format"] != "metadata" or params["metadataHeaders"] not in (["Subject"], ["Subject", "From"])
                or params["fields"] != "id,internalDate,payload(headers(name,value))"):
            raise AssertionError("Unexpected Gmail metadata request")
        return data

    def run(self, args, **kwargs):
        if (args[:3] != ["gws", "gmail", "users"] or args[-4:-1] != ["--format", "json", "--params"]
                or not 0 < kwargs.get("timeout", 0) <= 30):
            raise AssertionError("Unexpected CLI invocation")
        method, params = " ".join(args[3:-4]), json.loads(args[-1])
        self.calls.append((method, params))
        data = self.reply(method, params)
        return subprocess.CompletedProcess(args, int("error" in data), json.dumps(data).encode())


class GmailSync(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        stage(self.root, "gmail", cases()["gmail"])
        self.box = Mailbox()
        self.progress = None
        self.iteration = 0
        self.addCleanup(sys.path.__setitem__, slice(None), sys.path[:])

    def poll(self, commit=True):
        self.iteration += 1
        self.folder = self.root / str(self.iteration)
        self.folder.mkdir()
        if self.progress is not None:
            (self.folder / ".mail-state.json").write_bytes(self.progress)
        spec = importlib.util.spec_from_file_location("gmail_worker", self.root / "collect.py")
        worker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(worker)
        with (mock.patch.dict(os.environ, PERSONOS_MAIL_CURSOR="1"),
              mock.patch("subprocess.run", self.box.run), mock.patch("time.time", return_value=self.box.now)):
            worker.collect(dict(output=str(self.folder), account=ADDRESS.upper(), id="gmail"))
        proposal = (self.folder / ".mail-next.json").read_bytes()
        for private in [b"Water ", b"River", ADDRESS.encode()]:
            self.assertNotIn(private, proposal)
        if commit:
            self.progress = proposal
        feed = self.folder / "gmail.posfeed"
        return batch(feed.read_bytes())[0] if feed.exists() else []

    def drain(self):
        rows = []
        for _ in range(40):
            part = self.poll()
            self.assertLessEqual(len(part), 20)
            rows.extend(part)
            if not json.loads(self.progress)["more"]:
                return rows
        self.fail("Gmail did not finish paging")

    def assert_message_link(self, row, key, first_line):
        content, link = row["text"].split("\n")
        self.assertEqual(content, first_line)
        self.assertNotIn(ADDRESS, str(row))
        self.assertEqual(row["id"], digest(key))
        parts = urlsplit(link)
        self.assertEqual((parts.scheme, parts.netloc, parts.path, parts.fragment),
                         ("https", "accounts.google.com", "/AccountChooser", ""))
        self.assertEqual(parse_qs(parts.query, strict_parsing=True), {
            "continue": ["https://mail.google.com/mail/#all/" + key],
        })

    def test_seven_day_seed_and_burst_with_equal_timestamps(self):
        for i in range(123):
            self.box.add(f"old{i}", NOW - 7 * DAY)
        self.box.add("outside", NOW - 7 * DAY - 1)
        rows = self.drain()
        self.assertCountEqual([row["id"] for row in rows], [digest(f"old{i}") for i in range(123)])
        self.assertEqual(rows[0]["account"], digest("google/" + ADDRESS))
        self.assert_message_link(rows[0], "old0", "From: River")
        query = f"after:{NOW - 7 * DAY - 1} before:{NOW + 1}"
        self.assertEqual({p["q"] for m, p in self.box.calls if m == "messages list"}, {query})
        for i in range(131):
            self.box.change(messagesAdded=[self.box.add(f"new{i}")])
        self.box.change(messagesAdded=[self.box.add(f"group{i}") for i in range(45)])
        rows = self.drain()
        expected = [f"new{i}" for i in range(131)] + [f"group{i}" for i in range(45)]
        self.assertCountEqual([row["id"] for row in rows], list(map(digest, expected)))
        self.assertEqual(len({row["timestamp"] for row in rows}), 1)
        self.assertEqual(self.poll(), [])

    def test_subject_only(self):
        self.box.add("letter")
        with mock.patch.dict(os.environ, PERSONOS_MAIL_SUBJECT_ONLY="1"):
            row, = self.poll()
        self.assert_message_link(row, "letter", "Water letter")
        self.assertNotIn("River", str(row))
        self.assertEqual([q["metadataHeaders"] for method, q in self.box.calls if method == "messages get"],
                         [["Subject"]])

    def test_link_uses_only_the_verified_message_id(self):
        self.poll()
        key = "19a0000deadbeef0"
        self.box.change(messagesAdded=[self.box.add(key)])
        msg = self.box.messages[key]
        msg.update(threadId="different", labelIds=[])
        msg["payload"]["headers"][0]["value"] = "Re: notes &continue=https://example.invalid/"
        row, = self.poll()
        self.assert_message_link(row, key, "From: River")

    def test_unsafe_link_ids_cannot_publish_or_advance(self):
        for key in ("m?continue=other", "m&service=other", "../m", "m#drafts", "m%2f", "m\n", "a" * 129):
            with self.subTest(key=key):
                self.box.messages.clear()
                self.box.add(key)
                with self.assertRaisesRegex(ValueError, "Invalid message ID"):
                    self.poll()
                self.assertFalse((self.folder / ".mail-next.json").exists())
                self.assertFalse((self.folder / "gmail.posfeed").exists())

    def test_replay_and_failure_do_not_skip_mail(self):
        self.poll()
        self.box.change(messagesAdded=[self.box.add(f"m{i}") for i in range(43)])
        first = self.poll(commit=False)
        self.assertEqual(self.poll(), first)
        self.box.fail["m28"] = 503
        with self.assertRaisesRegex(Exception, "Gmail request failed"):
            self.poll()
        self.assertFalse((self.folder / ".mail-next.json").exists())
        self.assertFalse((self.folder / "gmail.posfeed").exists())
        self.box.fail.clear()
        self.assertCountEqual([row["id"] for row in first + self.drain()], [digest(f"m{i}") for i in range(43)])

    def test_history_expires_and_replays_changes_during_rescan(self):
        self.poll()
        self.box.now += DAY * 15
        self.box.expired.add("100")
        for i in range(121):
            self.box.add(f"backlog{i}", NOW + DAY)
        self.box.head = 500
        rows = self.poll()
        self.box.change(messagesAdded=[self.box.add("live", self.box.now + 60)])
        rows += self.drain()
        repair = [p for m, p in self.box.calls if m == "messages list"][1:]
        self.assertEqual({p["q"] for p in repair}, {f"after:{NOW - DAY - 1} before:{self.box.now + 1}"})
        self.assertCountEqual([row["id"] for row in rows], [digest(f"backlog{i}") for i in range(121)] + [digest("live")])
        self.assertEqual(json.loads(self.progress)["state"]["historyId"], str(self.box.head))

    def test_archived_deleted_other_labels_and_partial_history(self):
        self.poll()
        arrived = self.box.add("archived")
        self.box.messages["archived"]["labelIds"] = []
        self.box.add("draft", labels=("DRAFT",))
        self.box.add("unknown")
        self.box.change(messagesAdded=[arrived, added("deleted"), added("spam", ["SPAM"]),
                                       added("draft", None), added("unknown", None)],
                        labelsAdded=[labeled("archived")])
        self.box.add("moved")
        self.box.change(labelsAdded=[labeled("moved")])
        self.assertCountEqual([r["id"] for r in self.poll()], list(map(digest, ["archived", "unknown", "moved"])))
        headers = {p["id"] for m, p in self.box.calls if m == "messages get" and p["format"] == "metadata"}
        self.assertTrue(headers.isdisjoint({"draft", "spam"}))

    def test_new_arrivals_during_history_paging(self):
        self.poll()
        for i in range(25):
            self.box.change(messagesAdded=[self.box.add(f"page{i}")])
        first = self.poll()
        through = self.box.head
        self.box.change(messagesAdded=[self.box.add("live")])
        second = self.poll()
        self.assertEqual(json.loads(self.progress)["state"]["historyId"], str(through))
        self.assertEqual(len(first + second), 25)
        self.assertEqual([r["id"] for r in self.drain()], [digest("live")])

    def test_metadata_only_grant_and_account_switch(self):
        self.box.metadata_only = True
        self.box.add("recent")
        self.box.add("old", NOW - 8 * DAY)
        self.assertEqual([row["id"] for row in self.poll()], [digest("recent")])
        self.box.change(messagesAdded=[self.box.add("next")])
        self.box.switch = True
        with self.assertRaisesRegex(ValueError, "Unexpected Gmail account"):
            self.poll()
        self.assertFalse((self.folder / ".mail-next.json").exists())
        self.assertFalse((self.folder / "gmail.posfeed").exists())
        self.box.switch = False
        self.assertEqual([row["id"] for row in self.poll()], [digest("next")])


if __name__ == "__main__":
    main()
