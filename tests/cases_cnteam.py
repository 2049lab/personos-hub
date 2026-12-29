"""Synthetic official CLI replies for scheduled installation tests."""
from datetime import datetime, timedelta, timezone


def cases():
    today = datetime.now(timezone(timedelta(hours=8))).replace(hour=11, minute=0, second=0, microsecond=0)
    after = today + timedelta(hours=1)
    local = "%Y-%m-%d %H:%M:%S"
    profile = "dingDemo:RiverA"
    prefix = f"dws --profile {profile} "
    auth = prefix + "auth status --readonly --format json"
    status = dict(success=True, authenticated=True, corp_id="dingDemo", user_id="RiverA")
    calendars = [dict(calendarId="mine", type="primary", privilege="owner"),
                 dict(calendarId="hidden", type="shared", privilege="owner")]
    event = dict(id="ev1", summary="Spring garden", description="hidden", status="normal",
                 start=dict(dateTime=today.isoformat()), end=dict(dateTime=after.isoformat()))
    task = dict(taskId="t1", subject="Order seeds", dueTime=int(today.timestamp()) * 1000)
    todo = prefix + ("todo +get-my-tasks --status {} --role-types executor --plan-finish-start <*> "
                     "--plan-finish-end <*> --all --max-pages 5 --format json")
    ding = [
        (auth, status),
        (prefix + "calendar book list --format json", dict(success=True, result=calendars)),
        (prefix + "calendar event list --calendar-id mine --start <*> --end <*> --limit 100 --format json",
         dict(success=True, result=dict(events=[event], hasMore=False))),
        (todo.format("false"), dict(data=dict(complete=True, todos=[task]))),
        (todo.format("true"), dict(data=dict(complete=True, todos=[]))),
        (auth, status.copy()),
    ]

    me = "woRiverA"
    who = "wecom-cli identity whoami"
    identity = dict(userid=me, bot_id="hidden")
    schedule = dict(schedule_id="s1", subject="Library visit", is_share_cal=False,
                    begin_time=today.strftime(local), end_time=after.strftime(local),
                    attendees=[dict(userid=me, name="hidden")], location="hidden")
    task = dict(todo_id="td1", title="Return books", followers=[dict(userid=me, user_status="accept")],
                status="proceed", create_time=today.strftime(local), description="hidden")
    wecom = [
        (who, identity),
        ("wecom-cli calendar schedules list --json <*>", dict(schedule_list=[schedule], schedule_list_count=1)),
        ("wecom-cli todo list --json <*>", dict(items=[task], has_more=False)),
        (who, identity.copy()),
    ]
    return {
        "dingtalk": dict(job=dict(account=profile), cli=ding, expected=["Spring garden", "Order seeds"]),
        "wecom": dict(job=dict(account=me), cli=wecom, expected=["Library visit", "Return books"]),
    }
