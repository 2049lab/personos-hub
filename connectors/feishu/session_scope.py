"""Read the signed-in user's primary calendar and assigned Feishu tasks."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import re
from zoneinfo import ZoneInfo

from cnwork import clean, cursor, query, record, utc

SOURCE = "feishu"


def get(path: str, **params) -> dict:
    args = ["lark-cli", "api", "GET", "/open-apis/" + path, "--as", "user"]
    if params:
        args.extend(["--params", json.dumps(params, separators=(",", ":"))])
    return query(args)


def verify(owner: str) -> None:
    if (not re.fullmatch(r"ou_[A-Za-z0-9_-]+", owner)
            or get("authen/v1/user_info").get("open_id") != owner):
        raise ValueError("Account mismatch")


def event_time(value: dict) -> datetime:
    if value.get("date"):
        midnight = datetime.strptime(value["date"], "%Y-%m-%d")
        zone = value.get("timezone")
        return midnight.replace(tzinfo=ZoneInfo(zone)) if zone else midnight.astimezone()
    return datetime.fromtimestamp(int(value["timestamp"]), timezone.utc)


def events(now: datetime) -> list[dict]:
    begin, end = now - timedelta(days=7), now + timedelta(days=7)
    data = get("calendar/v4/calendars/primary/events/instance_view",
               start_time=str(int(begin.timestamp())), end_time=str(int(end.timestamp())))
    rows = []
    for item in data["items"] or []:
        title = clean(item.get("summary"))
        if (not title or not item.get("event_id") or item.get("status") == "cancelled"
                or item.get("self_rsvp_status") in ("decline", "declined")):
            continue
        start, finish = event_time(item["start_time"]), event_time(item["end_time"])
        if finish < begin or start >= end:
            continue
        if item["start_time"].get("date"):
            period = f'{item["start_time"]["date"]} 至 {item["end_time"]["date"]}（全天，结束日不含）'
        else:
            period = f"{utc(start)} 至 {utc(finish)}"
        rows.append(record(("event", item["event_id"]), title, f"飞书日程 · {title}\n{period}", start))
    return rows


def millis(value) -> datetime:
    return datetime.fromtimestamp(int(value) // 1000, timezone.utc)


def task(item: dict, owner: str) -> dict | None:
    title = clean(item.get("summary"))
    if not title or not item.get("guid") or not any(
        m.get("id") == owner and m.get("role") == "assignee" and m.get("type", "user") == "user"
        for m in item.get("members") or []
    ):
        return None
    completed = int(item.get("completed_at") or 0)
    when = millis(completed or item["created_at"])
    state = "已完成" if completed else "待完成"
    lines = [f"飞书任务 · {state} · {title}", f"{'完成' if completed else '创建'}时间 {utc(when)}"]
    due = item.get("due") or {}
    if int(due.get("timestamp") or 0):
        deadline = millis(due["timestamp"])
        lines.append("截止 " + (deadline.astimezone().date().isoformat() if due.get("is_all_day") else utc(deadline)))
    return record(("task", item["guid"]), title, "\n".join(lines), when)


def collect(owner: str, now: datetime) -> list[dict]:
    rows = events(now)
    for completed in ("false", "true"):
        params = dict(type="my_tasks", user_id_type="open_id", page_size=50, completed=completed)
        seen = set()
        for _ in range(2):
            data = get("task/v2/tasks", **params)
            for item in data["items"] or []:
                row = task(item, owner)
                if row:
                    rows.append(row)
            token = cursor(data, "page_token", seen)
            if not token:
                break
            params["page_token"] = token
    return rows
