"""Personal meeting history, schedule and existing owner-assigned action items."""
from __future__ import annotations

from datetime import datetime, timedelta
import re
import subprocess

from cnwork import clean, cursor, query, record, run, utc

SOURCE = "tencent-meeting"


def verify(owner: str) -> None:
    status = run(["tmeet", "auth", "status"]).splitlines()
    ids = [line.split(":", 1)[1].strip() for line in status if line.strip().startswith("OpenId:")]
    expired = {line.split(":", 1)[0].strip() for line in status
               if line.partition(":")[2].strip().startswith("expired")}
    if (not status or status[0].strip() != "Logged in" or ids != [owner]
            or {"AccessToken", "RefreshToken"} <= expired):
        raise ValueError("Account mismatch")


def meetings(action: str, begin: datetime, end: datetime):
    args = ["tmeet", "meeting", action, "--start", utc(begin), "--end", utc(end)]
    if action == "list":
        args += ["--show-all-sub", "1", "--page-size", "20"]
    else:
        args += ["--page-size", "30"]
    seen = set()
    page = []
    for _ in range(3):
        data = query([*args, *page, "--format", "json"])
        for item in data["meeting_info_list"] or []:
            if (not item.get("meeting_id") or not clean(item.get("subject")) or not item.get("start_time")
                    or item.get("status") in ("已取消", "cancelled")):
                continue
            start = datetime.fromisoformat(item["start_time"])
            if begin <= start < end:
                yield start, item
        token = cursor(data, "next_page_token", seen)
        if not token:
            break
        page = ["--page-token", token]


def action_items(file_id: str, owner: str) -> list[str]:
    # This command only reads existing structured todos. It cannot request access or generation.
    try:
        data = query(["tmeet", "record", "content", "--action", "todos",
                      "--record-file-id", file_id, "--format", "json"])
    except (ValueError, subprocess.TimeoutExpired):
        # The cloud file can lack notes or lose access after listing. Never try another route.
        return []
    result = []
    for todo in data.get("todos") or []:
        content = clean(todo.get("content"))
        if content and any(p.get("openId") == owner for p in todo.get("executorList") or []):
            result.append(content)
    return result


def ready_files(item: dict):
    for file in item.get("records") or []:
        file_id = file.get("record_file_id")
        if (file.get("permission_status") == "can_view"
                and str(file.get("state")).startswith("转码完成")
                and isinstance(file_id, str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,256}", file_id)):
            yield file_id


def meeting(item: dict, start: datetime, state: str) -> dict:
    title = clean(item["subject"])
    interval = utc(start)
    if item.get("end_time"):
        interval += " 至 " + utc(datetime.fromisoformat(item["end_time"]))
    sub = item.get("sub_meeting_id") or item.get("current_sub_meeting_id") or ""
    return record(("meeting", str(item["meeting_id"]), str(sub)), title,
                  f"腾讯会议 · {title}\n{interval}\n{state}", start)


def collect(owner: str, now: datetime) -> list[dict]:
    history = list(meetings("list-ended", now - timedelta(days=7), now))
    schedule = meetings("list", now - timedelta(days=1), now + timedelta(days=7))
    rows = [meeting(item, start, "会议安排") for start, item in schedule]
    checked = set()
    for start, item in sorted(history, key=lambda pair: pair[0], reverse=True):
        rows.append(meeting(item, start, "已结束"))
        for file_id in ready_files(item):
            if len(checked) >= 3 or file_id in checked:
                continue
            checked.add(file_id)
            todos = list(dict.fromkeys(action_items(file_id, owner)))[:20]
            if todos:
                # Keep these separate so a later meeting-only pass cannot erase action items.
                title = "分配给我的会后待办 · " + clean(item["subject"])
                rows.append(record(("todos", file_id), title, "\n".join([title, *todos]), start))
    return rows
