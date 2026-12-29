"""Small synthetic accounts with fields the collector must discard."""
from __future__ import annotations

OWNER = "11111111-1111-4111-8111-111111111111"
WORKOUT = "22222222-2222-4222-8222-222222222222"
TASK = "33333333-3333-4333-8333-333333333333"
OTHER = "44444444-4444-4444-8444-444444444444"
PRIVATE = "Do not copy private activity details"


def cases():
    return {
        "hevy": dict(job={}, replies=[
            ("api.hevyapp.com", "GET /v1/user/info", dict(data=dict(id=OWNER, name=PRIVATE))),
            ("api.hevyapp.com", "GET /v1/workouts?page=1&pageSize=10", dict(page=1, page_count=4, workouts=[
                dict(id=WORKOUT, title=PRIVATE, description=PRIVATE, start_time="2026-05-04T23:50:00+02:00",
                     end_time="2026-05-05T00:10:00+02:00", media=[dict(url=PRIVATE)],
                     exercises=[dict(title=PRIVATE, sets=[dict(weight_kg=20), dict(weight_kg=25)])])
            ]))
        ], expected=["Duration 1200 s", "Exercises 1", "Sets 2"]),
        "habitica": dict(job=dict(account=OWNER), replies=[
            ("habitica.com", "GET /api/v3/tasks/user?type=completedTodos&history=false", dict(success=True, data=[
                dict(_id=TASK, id=TASK, userId=OWNER, text="Order tomato seeds", type="todo", completed=True,
                     notes=PRIVATE, tags=[PRIVATE], checklist=[dict(text=PRIVATE)], group=dict(assignedUsers=[]),
                     dateCompleted="2026-05-04T23:30:00.614Z"),
                dict(_id=OTHER, userId=OWNER, text="Repair the garden gate", notes=PRIVATE, type="todo",
                     completed=True, dateCompleted="2026-05-05T00:15:00+02:00"),
            ]))
        ], expected=["Order tomato seeds", "Repair the garden gate"]),
        "rescuetime": dict(job=dict(account="sample-clock"), replies=[
            ("www.rescuetime.com", "GET /anapi/daily_summary_feed", [
                dict(date="2026-05-04", total_hours=6.25, productivity_pulse=76,
                     all_productive_percentage=70.5, all_distracting_percentage=12.5, notes=PRIVATE)
            ])
        ], expected=["Tracked 6.25 h", "Productivity Pulse 76/100", "Productive 70.5%", "Distracting 12.5%"])
    }
