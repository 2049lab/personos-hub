"""Synthetic official CLI replies for the two connected personal sessions."""
from datetime import datetime, timedelta, timezone


def cases():
    now = datetime.now(timezone.utc).replace(microsecond=0)
    past, future = now - timedelta(days=1), now + timedelta(days=1)
    owner = "ou_fixture900"
    tencent = "FixtureOpenId200"
    login = ("lark-cli api GET /open-apis/authen/v1/user_info --as user",
             dict(ok=True, identity="user", data=dict(open_id=owner, email="Private email")))
    status = ("tmeet auth status", f"Logged in\n  OpenId:  {tencent}\n  UserName:  Private username\n")
    member = dict(id=owner, role="assignee", type="user")
    tasks = 'lark-cli api GET /open-apis/task/v2/tasks --as user --params ' \
            '{"type":"my_tasks","user_id_type":"open_id","page_size":50,"completed":"'
    record = dict(permission_status="can_view", state="转码完成，可根据录制文件权限进行下一步",
                  record_file_id="file_fixture", url="Private recording link")
    meeting = dict(meeting_id="1234567890123456789", subject="Spring garden review",
                   start_time=past.isoformat(), end_time=(past + timedelta(minutes=30)).isoformat(),
                   join_url="Private meeting link", description="Private notes", records=[
                       record, dict(record, record_file_id="unavailable", permission_status="can_apply")])
    return {
        "feishu": dict(job=dict(account=owner), cli=[
            login,
            ("lark-cli api GET /open-apis/calendar/v4/calendars/primary/events/instance_view "
             "--as user --params <*>", dict(ok=True, identity="user", data=dict(items=[
                 dict(event_id="series_123", summary="Garden planning", status="confirmed",
                      start_time=dict(timestamp=str(int(future.timestamp()))),
                      end_time=dict(timestamp=str(int(future.timestamp()) + 3600)),
                      attendees=[dict(name="Private guest")], description="Private agenda")
             ]))),
            (tasks + 'false"}', dict(ok=True, identity="user", data=dict(has_more=False, items=[
                dict(guid="task1", summary="Check soil", created_at=str(int(past.timestamp()) * 1000),
                     due=dict(timestamp=str(int(future.timestamp()) * 1000)), members=[member],
                     description="Private description"),
                dict(guid="task2", summary="Private followed task", members=[dict(member, role="follower")])
            ]))),
            (tasks + 'true"}', dict(ok=True, identity="user", data=dict(has_more=False, items=[
                dict(guid="task3", summary="Order herbs", completed_at=str(int(past.timestamp()) * 1000),
                     members=[member], url="Private task url")
            ]))),
            login,
        ], expected=["Garden planning", "Check soil", "Order herbs"]),
        "tencent-meeting": dict(job=dict(account=tencent), cli=[
            status,
            ("tmeet meeting list-ended --start <*> --end <*> --page-size 30 --format json",
             dict(ok=True, code=0, data=dict(has_more=False, meeting_info_list=[meeting]))),
            ("tmeet meeting list --start <*> --end <*> --show-all-sub 1 --page-size 20 --format json",
             dict(ok=True, code=0, data=dict(meeting_info_list=[
                 dict(meeting_id="2222222222222222222", subject="Garden tour", status="待开始",
                      start_time=future.isoformat(), end_time=(future + timedelta(hours=1)).isoformat())
             ]))),
            ("tmeet record content --action todos --record-file-id file_fixture --format json",
             dict(ok=True, code=0, data=dict(todos=[
                 dict(content="Send garden photos", executorList=[dict(openId=tencent, nick="Private name")]),
                 dict(content="Private other task", executorList=[dict(openId="other")]),
                 dict(content="Private unassigned task", executorList=[])
             ]))),
            status,
        ], expected=["Spring garden review", "Send garden photos", "Garden tour"]),
    }
