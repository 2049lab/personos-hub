"""Exercise both official CLI protocols without invoking a CLI or accessing any login."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / p) for p in ("shared/cnwork", "shared/snapshots", "tests")]
from cases_cnwork import cases
import cnwork
from publish import batch


def load_service(slug):
    path = ROOT / "connectors" / slug / "session_scope.py"
    spec = importlib.util.spec_from_file_location(slug, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PersonalSessions(unittest.TestCase):
    def setUp(self):
        self.cases = cases()

    def collect(self, slug, failed=False):
        case = self.cases[slug]
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()
            job = dict(case["job"], id=slug, output=str(folder))
            pending = iter(case["cli"])
            self.commands = []

            def cli(args, **kwargs):
                self.commands.append((args, kwargs))
                _, data = next(pending)
                if isinstance(data, Exception):
                    raise data
                payload = data if isinstance(data, str) else json.dumps(data)
                return subprocess.CompletedProcess(args, 0, payload.encode())

            with patch.object(cnwork.subprocess, "run", side_effect=cli), \
                    patch.object(sys, "stdin", io.StringIO(json.dumps(job))):
                if failed:
                    with self.assertRaises(SystemExit) as exc:
                        cnwork.main(load_service(slug))
                    self.assertNotIn("Private", str(exc.exception))
                    self.assertFalse(list(folder.iterdir()))
                    return []
                cnwork.main(load_service(slug))
            self.assertEqual(len(self.commands), len(case["cli"]))
            for args, options in self.commands:
                self.assertNotIn(job["account"], args)
                self.assertFalse(options.get("shell"))
                self.assertEqual(options["stdin"], subprocess.DEVNULL)
                self.assertEqual(options["stderr"], subprocess.DEVNULL)
                self.assertTrue(0 < options["timeout"] <= 15)
            path = folder / f"{slug}.posfeed"
            if not path.exists():
                return []
            rows, owner = batch(path.read_bytes())
            self.assertEqual(owner[0], slug)
            self.assertNotIn(job["account"], str(rows))
            self.assertNotIn("Private", str(rows))
            return rows

    def test_replay_owner_filtering_and_privacy(self):
        for slug in self.cases:
            with self.subTest(slug=slug):
                rows = self.collect(slug)
                self.assertEqual(len(rows), 3)
                self.assertEqual(rows, self.collect(slug))
                for marker in self.cases[slug]["expected"]:
                    self.assertIn(marker, str(rows))
                if slug == "feishu":
                    self.assertIn("截止", str(rows))
                    self.assertIn("已完成", str(rows))
                    for args, _ in self.commands:
                        self.assertEqual(args[:3], ["lark-cli", "api", "GET"])
                        self.assertEqual(args[4:6], ["--as", "user"])
                    bounds = json.loads(self.commands[1][0][-1])
                    self.assertEqual(int(bounds["end_time"]) - int(bounds["start_time"]), 14 * 86400)
                else:
                    self.assertNotIn("file_fixture", str(rows))
                    self.assertNotIn("1234567890123456789", str(rows))

    def test_wrong_account_and_profile_switch_fail_closed(self):
        for slug, mismatch in [
            ("tencent-meeting", "Logged in\n  OpenId:  other\n"),
            ("feishu", dict(ok=True, identity="user", data=dict(open_id="ou_other"))),
        ]:
            for index in (0, -1):
                self.cases = cases()
                self.cases[slug]["cli"][index] = ("wrong", mismatch)
                self.collect(slug, failed=True)
                self.assertEqual(len(self.commands), 1 if index == 0 else 5)

    def test_tencent_expired_refresh_and_ambiguous_status(self):
        cli = self.cases["tencent-meeting"]["cli"]
        command, status = cli[0]
        cli[0] = (command, status + "  AccessToken:  expired (at yesterday)\n  RefreshToken:  valid\n")
        self.assertEqual(len(self.collect("tencent-meeting")), 3)
        for suffix in ("  AccessToken:  expired (at yesterday)\n  RefreshToken: expired (at yesterday)",
                       "  OpenId: other\n"):
            cli[0] = (command, status + suffix)
            self.collect("tencent-meeting", failed=True)
            self.assertEqual(len(self.commands), 1)

    def test_malformed_failed_or_timed_out_requests_leave_no_partial_output(self):
        for slug in self.cases:
            for failed in ("Private broken response", dict(ok=False, code=403, data={}),
                           subprocess.TimeoutExpired("Private command", 15)):
                self.cases[slug]["cli"][2] = ("failure", failed)
                self.collect(slug, failed=True)
                self.assertEqual(len(self.commands), 3)
        self.cases = cases()
        self.cases["feishu"]["cli"][1][1]["identity"] = "bot"
        self.collect("feishu", failed=True)
        self.assertEqual(len(self.commands), 2)

    def test_feishu_daily_event_and_declined_or_cancelled_slots(self):
        events = self.cases["feishu"]["cli"][1][1]["data"]["items"]
        day = datetime.now(timezone.utc).date()
        events.extend([
            dict(events[0], event_id="declined", self_rsvp_status="decline", summary="Private declined"),
            dict(events[0], event_id="cancelled", status="cancelled", summary="Private cancelled"),
            dict(events[0], event_id="all-day", summary="Garden holiday",
                 start_time=dict(date=str(day)), end_time=dict(date=str(day + timedelta(days=1)))),
        ])
        rows = self.collect("feishu")
        self.assertEqual(len(rows), 4)
        midnight = datetime.combine(day, datetime.min.time()).astimezone(timezone.utc)
        self.assertEqual(rows[1]["timestamp"], midnight.strftime("%Y-%m-%dT%H:%M:%SZ"))
        self.assertIn("全天", rows[1]["text"])

    def test_feishu_all_day_event_honors_explicit_timezone(self):
        feishu = load_service("feishu")
        for month, offset in [(1, 8), (7, 7)]:
            value = dict(date=f"2026-{month:02d}-15", timezone="America/Los_Angeles")
            self.assertEqual(feishu.event_time(value), datetime(2026, month, 15, offset, tzinfo=timezone.utc))

    def test_feishu_paging_and_stable_task_on_completion(self):
        cli = self.cases["feishu"]["cli"]
        before = self.collect("feishu")[1]
        page = cli[2][1]["data"]
        todo = page["items"][0]
        page.update(has_more=True, page_token="next-page")
        cli.insert(3, ("next", dict(ok=True, identity="user", data=dict(items=[todo], has_more=False))))
        cli[4][1]["data"]["items"].append(dict(todo, completed_at=todo["due"]["timestamp"]))
        rows = self.collect("feishu")
        self.assertEqual(len(rows), 3)
        self.assertEqual(before["id"], rows[1]["id"])
        self.assertIn("已完成", rows[1]["text"])
        self.assertEqual(json.loads(self.commands[3][0][-1])["page_token"], "next-page")
        cli[3][1]["data"].update(has_more=True, page_token="next-page")
        self.collect("feishu", failed=True)

    def test_tencent_paging_and_unavailable_todos(self):
        cli = self.cases["tencent-meeting"]["cli"]
        page = cli[1][1]["data"]
        page.update(has_more=True, next_page_token="next-page")
        cli.insert(2, ("next", dict(ok=True, code=0, data=dict(meeting_info_list=[]))))
        cli[4] = ("unavailable", dict(ok=False, code=403, message="Private failure"))
        rows = self.collect("tencent-meeting")
        self.assertEqual(len(rows), 2)
        self.assertEqual(self.commands[2][0][-4:], ["--page-token", "next-page", "--format", "json"])
        self.assertEqual(self.commands[-1][0], ["tmeet", "auth", "status"])

    def test_tencent_only_authorized_ready_files_and_non_cancelled_occurrences(self):
        cli = self.cases["tencent-meeting"]["cli"]
        item = cli[1][1]["data"]["meeting_info_list"][0]
        item["records"][0]["state"] = "转码中"
        item["records"].append(dict(permission_status="can_view", state="转码完成", record_file_id="../bad"))
        pending = cli[2][1]["data"]["meeting_info_list"]
        pending[0]["sub_meeting_id"] = "1"
        pending.append(dict(pending[0], sub_meeting_id="2", subject="Afternoon tour"))
        pending.append(dict(pending[0], sub_meeting_id="3", subject="Private cancelled", status="已取消"))
        cli.pop(3)
        rows = self.collect("tencent-meeting")
        self.assertEqual(len(rows), 3)
        self.assertIn("Afternoon tour", str(rows))
        self.assertFalse(any("record" in args for args, _ in self.commands))

    def test_empty_lists_succeed_without_a_snapshot(self):
        for slug, case in self.cases.items():
            for _, reply in case["cli"][1:-1]:
                reply["data"] = dict(items=[], meeting_info_list=[])
            if slug == "tencent-meeting":
                case["cli"].pop(3)
            self.assertEqual(self.collect(slug), [])


if __name__ == "__main__":
    unittest.main()
