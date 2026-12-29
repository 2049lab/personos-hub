"""Synthetic VNote 4.22 planner with dates encoded the way the editor writes them."""
from datetime import datetime, timedelta, timezone
import json


def meta(kind, **fields):
    body = json.dumps(fields, ensure_ascii=False, separators=(",", ":")).replace("-", r"\u002d")
    return f"<!-- {kind}: {body} -->"


HEADER = meta("todo", version=1) + "\n\n## Tasks\n" + meta("todo-list", id="list-id", default=True) + "\n\n"


def item(title, checked=False, **fields):
    return ("- [x] " if checked else "- [ ] ") + title + "\n  " + meta("todo-item", **fields) + "\n"


def cases():
    now = datetime.now(timezone.utc) - timedelta(hours=2)
    recent = now.isoformat(timespec="milliseconds").replace("+00:00", "Z")
    created = (now - timedelta(days=1)).isoformat(timespec="milliseconds")
    body = HEADER + item("Label seeds", id="seed-id", createdAt=created, due="2027-04-20", important=True)
    body += "\n  > Hidden details\n  - [x] Hidden step\n\n"
    body += item("Water roses", checked=True, id="rose-id", createdAt=created, completedAt=recent)
    return {"vnote": dict(job=dict(account="local"), directory={"Planner.todo": body.encode(),
                       "plan.md": b"Hidden notes"}, expected=["Label seeds", "2027-04-20", "Water roses", "已完成"])}
