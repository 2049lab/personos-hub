"""Offline account grants and realistic replies for the installed planning workers."""
from datetime import datetime, timedelta, timezone


def cases():
    now = datetime.now(timezone.utc)
    marvin = "serv.amazingmarvin.com"
    return {
        "amazingmarvin": dict(job={}, replies=[
            (marvin, "GET /api/me", dict(userId="9223372036854755301", email="sample@example.invalid")),
            (marvin, "GET /api/todayItems?date=", [
                dict(_id="plan1", db="Tasks", title="Send garden invitations", done=False,
                     dueDate=now.date().isoformat(), note="Private Marvin note"),
                dict(_id="plan2", db="Categories", type="project", title="Design a herb garden", done=True),
            ]),
        ], expected=["Send garden invitations", "Design a herb garden"]),
        "habitify": dict(job=dict(account="fixture-gardener"), replies=[
            ("api.habitify.me", "GET /v2/habits/journal?date=", dict(data=[
                dict(id="habit_123", name="Water seedlings", status="completed", type="good",
                     progress=dict(current=2, target=2, unit="rep", periodicity="daily")),
            ])),
        ], expected=["Water seedlings", "daily · 2 / 2 rep"]),
        "beeminder": dict(job={}, replies=[
            ("www.beeminder.com", "GET /api/v1/users/me.json?diff_since=", dict(
                username="fixture_gardener", goals=[
                    dict(id="4f9dd9fd86f22478d3000008", slug="seeds", title="Plant wildflowers",
                         updated_at=int(now.timestamp()), gunits="trays", description="Private goal details",
                         datapoints=[
                             dict(id="4f9dd9fd86f22478d3000009", timestamp=int((now - timedelta(hours=2)).timestamp()),
                                  value=3, comment="Private goal comment", creator="fixture_gardener",
                                  updated_at=int(now.timestamp()), is_initial=False, is_dummy=False),
                             dict(id="4f9dd9fd86f22478d3000010", timestamp=int((now - timedelta(days=12)).timestamp()),
                                  daystamp=(now - timedelta(days=12)).strftime("%Y%m%d"), value=2, creator=None,
                                  updated_at=int(now.timestamp()), is_initial=False, is_dummy=False),
                         ])
                ])),
        ], expected=["Plant wildflowers", "Goal progress · 3 trays", "Goal progress · 2 trays"]),
    }
