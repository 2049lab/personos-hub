"""Offline adapter and replay checks with fictional chat exports."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import local
import publish


def telegram(count=1):
    return dict(name="Seedlings", id=123, type="private_group", messages=[
        dict(id=i, type="message", date_unixtime=str(1700000000+i), text=f"Plant {i}", **{"from": "Alex"})
        for i in range(count)])


class LocalExportTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.source = self.root / "fixture.json"
        self.output = self.root / "garden.posfeed"
        self.second = self.root / "garden-0002.posfeed"

    def save(self, payload):
        self.source.write_text(payload if isinstance(payload, str) else json.dumps(payload), encoding="utf-8")

    def run_cli(self, source, *args, ok=True):
        process = subprocess.run([sys.executable, "-IB", local.__file__, source, self.source, self.output,
                                  "--account", "account-1", *args], timeout=15, capture_output=True)
        self.assertEqual(process.returncode, 0 if ok else 1, process.stderr)
        self.assertNotIn(b"SECRET", process.stderr + process.stdout)
        self.assertNotIn(str(self.root).encode(), process.stderr + process.stdout)
        return process

    def rows(self, output=None):
        data = (output or self.output).read_bytes()
        self.assertNotIn(b"SECRET", data)
        return publish.batch(data)[0]

    def test_telegram_text_only_scoped_ids_edit_and_replay(self):
        first = telegram()
        first["messages"][0]["text"] = ["Tea ", {"type": "text_link", "href": "SECRET", "text": "time"}]
        first["messages"].extend([dict(type="service", text="SECRET"), dict(type="message", text="", file="SECRET")])
        second = dict(telegram(), id=124)
        self.save({"chats": {"list": [first, second]}, "personal_information": "SECRET"})
        self.run_cli("telegram")
        a, b = self.rows()
        self.assertEqual(a["text"], "Alex: Tea time")
        self.assertEqual(a["timestamp"], "2023-11-14T22:13:20+00:00")
        self.assertEqual(a["source"], "telegram")
        self.assertNotEqual(a["id"], b["id"])
        self.assertEqual(self.output.stat().st_mode & 0o777, 0o600)
        before = self.output.stat()
        self.run_cli("telegram")
        self.assertEqual(self.output.stat().st_ino, before.st_ino)
        self.assertEqual(self.output.stat().st_mtime_ns, before.st_mtime_ns)
        self.save(telegram())
        self.run_cli("telegram")
        self.assertEqual(self.rows()[0]["id"], a["id"])
        self.assertEqual(self.rows()[0]["text"], "Alex: Plant 0")

    def test_slack_edited_and_deleted_text_not_republished(self):
        m = dict(type="message", user="user-1", text="SECRET", ts="1700000000.000100")
        self.save([dict(m, subtype="message_changed", original_ts=m["ts"], ts="1700000001.000100",
                        text="ready", previous=m), m,
                   dict(m, ts="1700000000.000200", text="another"),
                   dict(m, ts="1700000000.000300"),
                   dict(m, subtype="message_deleted", original_ts="1700000000.000300",
                        ts="1700000002.000100", previous=m),
                   dict(m, subtype="channel_join"), dict(m, bot_id="B-1")])
        self.run_cli("slack", "--chat", "channel-1")
        first, second = self.rows()
        self.assertEqual(first["text"], "user-1: ready")
        self.assertEqual(first["timestamp"], second["timestamp"])
        self.assertNotEqual(first["id"], second["id"])
        self.assertEqual(first["title"], "channel-1")
        other = local.collect("slack", self.source, "account-1", chat="channel-2")
        self.assertNotEqual(first["id"], other[0]["id"])

    def test_discord_reply_only_text_and_zone(self):
        m = dict(id="42", type="Reply", author=dict(nickname="Lo", isBot=False),
                 timestamp="2024-04-12T13:59:27.150+08:00", content="Tea", embeds=["SECRET"],
                 attachments=["SECRET"], reference={"text": "SECRET"})
        self.save(dict(channel=dict(id="room", name="春天"), messages=[
            m, dict(m, type="Call", content="SECRET"), dict(m, author=dict(isBot=True), content="SECRET")]))
        self.run_cli("discord")
        row, = self.rows()
        self.assertEqual(row["title"], "春天")
        self.assertEqual(row["text"], "Lo: Tea")
        self.assertEqual(row["timestamp"], "2024-04-12T05:59:27+00:00")
        self.save(dict(channel=dict(id="room", name="春天"),
                       messages=[dict(m, timestamp="2024-04-12T13:59:27")]))
        self.run_cli("discord", ok=False)
        self.assertEqual(self.rows(), [row])

    def test_whatsapp_ios_android_multiline_and_same_second(self):
        self.source = self.root / "room.txt"
        self.save("\ufeff[05/07/2025, 19:32:11] Pat: Tea?\r\nSecond line\r\n"
                  "\u200e[05/07/2025, 19:32:11] Pat: Tea?\r\n"
                  "[05/07/2025, 19:32:12] SECRET changed the icon\r\n"
                  "05/07/2025, 7:33\u202fpm - Kim: Yes!\n"
                  "05/07/2025, 7:34 pm - Kim: <Media omitted>\n"
                  "05/07/2025, 7:34 pm - Kim: \u200e<attached: SECRET>")
        self.run_cli("whatsapp", ok=False)
        self.run_cli("whatsapp", "--timezone", "Asia/Shanghai")
        first, second, third = self.rows()
        self.assertEqual(first["text"], "Pat: Tea?\nSecond line")
        self.assertEqual(first["timestamp"], "2025-07-05T11:32:11+00:00")
        self.assertNotEqual(first["id"], second["id"])
        self.assertEqual(third["timestamp"], "2025-07-05T11:33:00+00:00")
        self.save("12/31/25, 12:01 AM - Kim: New")
        self.run_cli("whatsapp", "--timezone", "UTC", "--date-order", "mdy")
        self.assertEqual(self.rows()[0]["timestamp"], "2025-12-31T00:01:00+00:00")
        self.save("2025-03-09, 02:30 - Kim: SECRET")
        self.run_cli("whatsapp", "--timezone", "America/New_York", ok=False)

    def test_chatgpt_only_visible_current_branch_and_no_tool_content(self):
        def node(parent, role="assistant", value="SECRET", **kwargs):
            msg = dict(author=dict(role=role), content=dict(content_type="text", parts=[value]))
            return dict(parent=parent, message={**msg, **kwargs})
        mapping = dict(root={"message": None}, user=node("root", "user", "Hello"), old=node("user"),
                       hidden=node("user", metadata=dict(is_visually_hidden_from_conversation=True)),
                       thinking=node("hidden", channel="analysis"),
                       system=node("thinking", "system"), call=node("system", recipient="python"),
                       tool=node("call", "tool"), thoughts=node("tool", content=dict(content_type="thoughts")),
                       final=node("thoughts", content={"content_type": "multimodal_text", "parts": [
                           {"content_type": "image_asset_pointer", "asset_pointer": "SECRET"}, "Welcome"]}))
        data = [dict(conversation_id="room", title="Garden", mapping=mapping, current_node="final",
                     create_time=1700000000)]
        self.save(data)
        self.run_cli("chatgpt")
        self.assertEqual([r["text"] for r in self.rows()], ["user: Hello", "assistant: Welcome"])
        for invalid in ("missing", "final"):
            mapping["user"]["parent"] = invalid
            self.save(data)
            self.run_cli("chatgpt", ok=False)
            self.assertEqual(len(self.rows()), 2)

    def test_claude_prefers_visible_structured_text(self):
        item = dict(uuid="m1", sender="human", created_at="2026-01-15T09:45:30.023Z", text="Question")
        hidden = dict(item, sender="assistant", text="SECRET", content=[dict(type="thinking", text="SECRET")])
        self.save([dict(uuid="room", name="Garden", chat_messages=[
            item, hidden, dict(item, sender="system", text="SECRET"),
            dict(hidden, uuid="m2", content=[dict(type="text", text="Ready"),
                                              dict(type="tool_use", text="SECRET")])])])
        self.run_cli("claude")
        self.assertEqual([r["text"] for r in self.rows()], ["human: Question", "assistant: Ready"])

    def test_reject_non_regular_or_damaged_input_without_replacing_output(self):
        self.save(telegram())
        self.run_cli("telegram")
        before = self.output.read_bytes()
        self.source.unlink()
        self.run_cli("telegram", ok=False)
        self.source.symlink_to(self.output)
        self.run_cli("telegram", ok=False)
        self.source.unlink()
        os.link(self.output, self.source)
        self.run_cli("telegram", ok=False)
        self.source.unlink()
        self.save('{"SECRET": "unfinished"')
        self.run_cli("telegram", ok=False)
        self.save(telegram(0))
        self.run_cli("telegram", ok=False)
        self.save(telegram(1))
        with patch.object(local, "MAX_INPUT", 10), self.assertRaises(local.ExportError):
            local.collect("telegram", self.source, "account-1")
        with self.assertRaises(local.ExportError):
            local.export("telegram", self.source, self.output, "other-account")
        self.assertEqual(self.output.read_bytes(), before)

    def test_page_boundaries_and_retiring_surplus_pages(self):
        data = telegram(2001)
        self.save(data)
        self.run_cli("telegram")
        self.assertEqual(len(self.rows()), 2000)
        self.assertEqual(len(self.rows(self.second)), 1)
        before = self.output.read_bytes()
        data["messages"][-1]["id"] = 0
        self.save(data)
        self.run_cli("telegram", ok=False)
        self.assertEqual(self.output.read_bytes(), before)
        self.save(telegram(2))
        self.run_cli("telegram")
        self.assertEqual(len(self.rows()), 2)
        self.assertFalse(self.second.exists())

    def test_page_byte_limit_and_bad_last_message(self):
        data = telegram(22)
        for m in data["messages"]:
            m["text"] = "花" * 140000
        self.save(data)
        self.run_cli("telegram")
        self.assertEqual(len(self.rows()) + len(self.rows(self.second)), 22)
        self.assertTrue(all(p.stat().st_size <= publish.MAX_BYTES for p in self.root.glob("*.posfeed")))
        before = self.output.read_bytes()
        data["messages"][0]["text"] = "changed"
        data["messages"][-1]["text"] = "花" * 200000
        self.save(data)
        self.run_cli("telegram", ok=False)
        self.assertEqual(self.output.read_bytes(), before)

    def test_ownership_conflict_and_linked_destination(self):
        self.save(telegram(2001))
        self.second.write_text("other producer")
        self.run_cli("telegram", ok=False)
        self.assertFalse(self.output.exists())
        self.assertEqual(self.second.read_text(), "other producer")
        self.second.unlink()
        self.output.symlink_to(self.source)
        saved = self.source.read_bytes()
        self.run_cli("telegram", ok=False)
        self.assertEqual(self.source.read_bytes(), saved)


if __name__ == "__main__":
    unittest.main()
