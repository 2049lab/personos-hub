"""Run the two staged CLI collectors with no access to a real CLI or account."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cases_cnteam import cases
from test_worker_contract import stage


class TeamTest(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.data = cases()

    def run_case(self, slug, failed=False):
        case = self.data[slug]
        folder = self.folder / slug
        if not folder.exists():
            folder.mkdir()
            stage(folder, slug, case)
        feed = folder / (slug + ".posfeed")
        previous = feed.read_bytes() if feed.exists() else None
        wire = folder / "wire.json"
        wire.write_text(json.dumps(dict(requests=[("", cmd, data) for cmd, data in case["cli"]],
                                        deny=False, repositories=[])))
        job = dict(case["job"], id=slug, output=str(folder))
        run = subprocess.run([sys.executable, "-IB", HERE / "worker_transport.py", folder / "collect.py", wire],
                             cwd=folder, capture_output=True, input=json.dumps(job).encode(), timeout=8,
                             env={"HOME": str(folder), "PATH": ""})
        self.assertEqual(run.returncode, int(failed), run.stderr)
        self.assertEqual(run.stdout, b"")
        contents = feed.read_bytes() if feed.exists() else None
        if failed:
            self.assertEqual(contents, previous)
        for value in ("hidden", "RiverA", "dingDemo"):
            self.assertNotIn(value.encode(), run.stderr + (contents or b""))
        return json.loads(contents or b"[]")

    def test_initial_identity_must_be_human_and_match(self):
        for slug, reply in (("dingtalk", dict(authenticated=True, success=True, corp_id="other", user_id="RiverA")),
                            ("wecom", dict(bot=dict(userid="woRiverA"))),
                            ("wecom", dict(userid="woRiverA", authorizer=dict(userid="woOther")))):
            self.data[slug]["cli"] = [(self.data[slug]["cli"][0][0], reply)]
            self.run_case(slug, failed=True)

    def test_identity_change_after_successful_queries_preserves_previous_snapshot(self):
        for slug, field in (("wecom", "userid"), ("dingtalk", "user_id")):
            self.assertEqual(len(self.run_case(slug)), 2)
            self.data[slug]["cli"][-1][1][field] = "woOther"
            self.run_case(slug, failed=True)

    def test_invalid_profile_cannot_be_used_as_a_flag(self):
        for slug in self.data:
            self.data[slug].update(job=dict(account="--version"), cli=[])
            self.run_case(slug, failed=True)

    def test_wecom_ownership_recurrence_and_paging(self):
        calls = self.data["wecom"]["cli"]
        calendar = calls[1][1]
        items = calendar["schedule_list"]
        event = items[0]
        event.update(repeat_rule=dict(is_repeat=True))
        items.extend([dict(event, subject="hidden", attendees=[dict(userid="woOther")]),
                      dict(event, subject="hidden", is_share_cal=True),
                      dict(event, begin_time=event["begin_time"][:11] + "15:00:00",
                           end_time=event["end_time"][:11] + "16:00:00")])
        calendar.update(schedule_list_count=len(items))
        tasks = calls[2][1]
        task = tasks["items"][0]
        tasks["items"].extend([dict(task, title="hidden", followers=[]),
                               dict(task, title="hidden", user_status="removed")])
        tasks.update(has_more=True, next_cursor="next")
        more = dict(task, creator=dict(userid="woRiverA"), followers=[], title="Read", todo_id="td2",
                    status="finished")
        calls.insert(3, ('wecom-cli todo list --json {"create_begin_time":<*>"status_filter":["finished","proceed"],'
                         '"limit":20,"cursor":"next"}', dict(items=[more], has_more=False)))
        rows = self.run_case("wecom")
        self.assertEqual(len({r["id"] for r in rows}), 4)
        self.assertEqual(sum(r["title"] == "Library visit" for r in rows), 2)
        self.assertTrue(any("已完成" in r["text"] and "我创建的" in r["text"] for r in rows))

    def test_ding_pages_skip_cancelled_and_advance_task(self):
        calls = self.data["dingtalk"]["cli"]
        page = calls[2][1]["result"]
        page.update(hasMore=True, nextCursor="next")
        event = page["events"][0]
        other = dict(event, summary="hidden", status="cancelled")
        calls.insert(3, (calls[2][0].replace("--format", "--cursor next --format"),
                         dict(success=True, result=dict(events=[event, other], hasMore=False))))
        first = self.run_case("dingtalk")
        self.assertEqual(len(first), 2)
        task = calls[4][1]["data"]["todos"].pop()
        calls[5][1]["data"]["todos"].append(task)
        second = self.run_case("dingtalk")
        self.assertEqual([r["id"] for r in first], [r["id"] for r in second])
        self.assertTrue(any("已完成" in r["text"] for r in second))

    def test_reject_incomplete_task_traversal(self):
        calls = self.data["dingtalk"]["cli"]
        calls[4][1]["data"]["complete"] = False
        del calls[5:]
        self.run_case("dingtalk", failed=True)
        calls = self.data["wecom"]["cli"]
        calls[2][1].update(has_more=True, next_cursor="repeated")
        calls[-1] = calls[2]
        self.run_case("wecom", failed=True)

    def test_missing_or_unowned_calendar(self):
        calls = self.data["dingtalk"]["cli"]
        calls[1][1]["result"][0]["privilege"] = "reader"
        del calls[2:]
        self.run_case("dingtalk", failed=True)
        calls = self.data["wecom"]["cli"]
        calls[1][1].update(errcode=403)
        del calls[2:]
        self.run_case("wecom", failed=True)


if __name__ == "__main__":
    unittest.main()
