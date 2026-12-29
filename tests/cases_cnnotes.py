"""Fictional posts and documents for the packaged Mac worker."""
from datetime import datetime, timedelta, timezone
import json


def cases():
    changed = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(timespec="milliseconds")
    doc = dict(book_id=314, type="Doc", last_editor_id=47, user_id=903, status="1",
               id=1045, title="编写观鸟手册", content_updated_at=changed, description="excluded summary")
    post = dict(ContentType="answer", Url="https://www.zhihu.com/answer/1234?tracking=excluded",
                CreatedAt=1712527828, Title="如何记录候鸟活动？", Summary="在迁徙季绘制观测图",
                CommentCount=6, LikeCount=1, FavoriteCount=2)
    hello = dict(protocolVersion="2025-06-18", capabilities={"tools": {}})
    tool = dict(name="memo_search", inputSchema=dict(type="object", properties={
        "start_date": {"type": "string"}, "end_date": {"type": "string"}, "limit": {"type": "integer"}}))
    memo = dict(slug="fixture_note_1", created_at=changed,
                content='<p>观察溪边的白鹭</p><img src="https://excluded.invalid/private">')
    notes = dict(content=[dict(type="text", text=json.dumps({"memos": [memo]}))])
    return {
        "flomo": dict(job=dict(account="fixture-notebook"), replies=[
            ("flomoapp.com", "POST /mcp initialize", dict(jsonrpc="2.0", id="1", result=hello)),
            ("flomoapp.com", "POST /mcp notifications/initialized", None),
            ("flomoapp.com", "POST /mcp tools/list", dict(jsonrpc="2.0", id="2", result={"tools": [tool]})),
            ("flomoapp.com", "POST /mcp tools/call", dict(jsonrpc="2.0", id="3", result=notes)),
        ], expected=["观察溪边的白鹭"]),
        "yuque": dict(job=dict(account="314"), replies=[
            ("www.yuque.com", "GET /api/v2/user", dict(data=dict(id=47, name="excluded name"))),
            ("www.yuque.com", "GET /api/v2/repos/314/docs?limit=100&offset=0&deleted=false&changed_at_gte=",
             dict(meta=dict(total=3), data=[doc, dict(doc, id=1050, last_editor_id=93, title="excluded editor"),
                                            dict(doc, id=1051, status="0", title="excluded draft")])),
        ], expected=["编写观鸟手册"]),
        "zhihu": dict(job=dict(account="fixture-birdwatcher"), replies=[
            ("developer.zhihu.com", "GET /api/v1/user/contents?ContentType=all&Limit=50&Offset=0&SortField=ts&SortOrder=desc",
             dict(Code=0, Message="success", Data=dict(Items=[post], Paging=dict(IsEnd=True, Totals=1)))),
        ], expected=["如何记录候鸟活动？", "在迁徙季绘制观测图"]),
    }
