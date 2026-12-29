"""Offline grants and official Open API response shapes for both task regions."""
from datetime import datetime, timedelta, timezone


def cases():
    completed = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%S.000%z")
    return {
        slug: dict(
            job=dict(account="garden-fixture"),
            replies=[
                (host, "POST /open/v1/task/filter", [
                    dict(id="water1", projectId="herbs", title="Water basil", status=0, kind="TEXT",
                         startDate="2026-04-05T01:00:00.000+0000", content="Private instructions"),
                    dict(id="repot2", projectId="shared", title="Repot mint", status=0,
                         assigneeUsername="owner@example.invalid", kind="CHECKLIST"),
                ]),
                (host, "POST /open/v1/task/completed", [
                    dict(id="water1", projectId="herbs", title="Water basil", status=2, kind="TEXT",
                         completedTime=completed, repeatFlag="RRULE:FREQ=DAILY"),
                ]),
                (host, "GET /open/v1/project/herbs/members", [
                    dict(username="owner@example.invalid", self=True),
                ]),
                (host, "GET /open/v1/project/shared/members", [
                    dict(username="owner@example.invalid", self=True),
                    dict(username="other@example.invalid", self=False),
                ]),
            ],
            expected=["Water basil", "Repot mint", "Completed"],
        )
        for slug, host in (("dida", "api.dida365.com"), ("ticktick", "api.ticktick.com"))
    }
