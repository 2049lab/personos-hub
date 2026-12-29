"""Synthetic host jobs for four live accounts, eight work apps and eleven export readers."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import plistlib


DATE = datetime(2026, 4, 2, 9, 30, 0, tzinfo=timezone.utc)
WHEN = DATE.isoformat().replace("+00:00", "Z")
EPOCH = int(DATE.timestamp())


def live_cases():
    channel = "123456789012345678"
    discord_path = f"/api/v10/channels/{channel}"
    oauth = dict(clientID="pos-client-928531", clientSecret="pos-secret-928531")
    access = dict(access_token="pos-access-928531", token_type="bearer", expires_in=3600)
    return {
        "slack-live": dict(
            job=dict(token="xoxp-pos-test-token-928531", channel="C8724"),
            replies=[
                ("slack.com", "POST /api/auth.test", dict(ok=True, team_id="T7123", user_id="U201")),
                ("slack.com", "GET /api/conversations.info", dict(ok=True, channel=dict(
                    id="C8724", name="greenhouse", is_channel=True, is_member=True))),
                ("slack.com", "GET /api/conversations.history", dict(ok=True, messages=[
                    dict(type="message", user="U203", ts=f"{EPOCH}.000104", text="Replant the sage")])),
            ],
            expected="Replant the sage"),
        "discord-live": dict(
            job=dict(channel=channel),
            replies=[
                ("discord.com", "GET /api/v10/users/@me", dict(id="103456789012345678", bot=True)),
                ("discord.com", "GET " + discord_path, dict(id=channel, type=0, guild_id="123456789012345671",
                                                           name="meadow")),
                ("discord.com", "GET " + discord_path + "/messages", [
                    dict(id="1423456789012345678", channel_id=channel, type=0, timestamp=WHEN,
                         author=dict(username="Aster", bot=False), content="Count the bluebells")]),
            ],
            expected="Count the bluebells"),
        "dropbox-live": dict(
            job=dict(oauth, refreshToken="pos-dropbox-refresh-928531"),
            replies=[
                ("api.dropboxapi.com", "POST /oauth2/token", access),
                ("api.dropboxapi.com", "POST /2/users/get_current_account", dict(account_id="dbid:fixture123")),
                ("api.dropboxapi.com", "POST /2/files/list_folder", dict(has_more=False, entries=[
                    {".tag": "file", "id": "id:workbook", "name": "Sunflower inventory.csv", "server_modified": WHEN}])),
            ],
            expected="Sunflower inventory.csv"),
        "box-live": dict(
            job=dict(oauth, refreshToken="pos-box-first-928531"),
            replies=[
                ("api.box.com", "POST /oauth2/token", dict(access, refresh_token="pos-box-next-928531")),
                ("api.box.com", "GET /2.0/users/me", dict(id="4201")),
                ("api.box.com", "GET /2.0/recent_items", dict(entries=[
                    dict(type="recent_item", interaction_type="item_open", interacted_at=WHEN,
                         item=dict(id="81304", type="file", name="Orchard sketch.pdf"))])),
            ],
            expected="Opened Orchard sketch.pdf"),
    }


def work_cases():
    user = dict(id=213)
    issue = dict(id=117, updated_at=WHEN, assignees=[user])
    page_id = "1247ae63-8cac-46ce-b140-aa2732a64ca3"
    page = dict(id=page_id, object="page", last_edited_time=WHEN,
                properties={"Name": dict(type="title", title=[dict(plain_text="Irrigation")])})
    linear_issue = dict(id="02dd470e-03bd-47f3-94aa-bb365a03f735", identifier="LEAF-9", title="Check frost covers",
                        updatedAt=WHEN, state=dict(name="Started"), url="https://linear.app/sample/issue/LEAF-9")
    assigned = dict(nodes=[linear_issue], pageInfo=dict(hasNextPage=False, endCursor=None))
    return {
        "github": dict(
            job={}, replies=[
                ("api.github.com", "GET /user", user),
                ("api.github.com", "GET /issues?filter=assigned&state=all", [
                    dict(issue, user=dict(id=315), title="Garden tracker", state="open",
                         body="Review seed index", html_url="https://github.com/demo/garden/issues/1")]),
                ("api.github.com", "GET /issues?filter=created&state=all", [
                    dict(id=118, updated_at=WHEN, assignees=[], user=user, title="Add soil chart", state="closed",
                         pull_request={}, html_url="https://github.com/demo/garden/pull/2")]),
            ],
            expected=["Review seed index", "Add soil chart", "PR · closed"]),
        "gitlab": dict(
            job={}, replies=[
                ("gitlab.com", "GET /api/v4/user", user),
                ("gitlab.com", "GET /api/v4/issues?scope=assigned_to_me", [dict(issue,
                    title="Verify rainfall sensor", state="opened",
                    web_url="https://gitlab.com/demo/garden/-/issues/3")]),
                ("gitlab.com", "GET /api/v4/merge_requests?scope=created_by_me", [
                    dict(id=117, title="Calibrate the sensor", state="merged", author=user, reviewers=[],
                         updated_at=WHEN, merged_at="2026-04-02T09:00:00Z")]),
                ("gitlab.com", "GET /api/v4/merge_requests?scope=reviews_for_me", [
                    dict(id=118, title="Review irrigation logic", state="opened", author=dict(id=72),
                         reviewers=[user], updated_at=WHEN, merged_at=None)]),
            ],
            expected=["Verify rainfall sensor", "Calibrate the sensor", "Review irrigation logic", "Merged at"]),
        "linear": dict(
            job={}, replies=[
                ("api.linear.app", "POST /graphql", dict(data=dict(viewer=dict(
                    id="ab43d3d7-bb49-4ab2-a57c-9f44f84b2566", assignedIssues=assigned)))),
            ],
            expected="Check frost covers"),
        "todoist": dict(
            job={}, replies=[
                ("api.todoist.com", "GET /api/v1/user", dict(id="213")),
                ("api.todoist.com", "GET /api/v1/tasks", dict(next_cursor=None, results=[
                    dict(id="6fTQfThrQm7h4w9X", content="Order potting mix", checked=False,
                         is_deleted=False, added_by_uid="213", responsible_uid=None, added_at=WHEN)])),
            ],
            expected="Order potting mix"),
        "trello": dict(
            job=dict(key="pos-trello-key-928531"), replies=[
                ("api.trello.com", "GET /1/members/me", dict(id="652db1d301abc99900000001")),
                ("api.trello.com", "GET /1/members/me/cards", [
                    dict(id="652db1d301abc99900000002", name="Prepare the nursery", closed=False,
                         idMembers=["652db1d301abc99900000001"], dateLastActivity=WHEN,
                         shortUrl="https://trello.com/c/Art9L0ep")]),
            ],
            expected="Prepare the nursery"),
        "notion": dict(
            job={}, replies=[
                ("api.notion.com", "GET /v1/users/me", dict(id="62e152d2-f22e-42ff-9443-d8dc3bb58e74")),
                ("api.notion.com", "POST /v1/search", dict(results=[page], has_more=False, next_cursor=None)),
                ("api.notion.com", f"GET /v1/blocks/{page_id}/children", dict(results=[
                    dict(type="paragraph", paragraph=dict(rich_text=[dict(plain_text="Open the north valve")]))])),
            ],
            expected="Open the north valve"),
        "asana": dict(
            job={}, replies=[
                ("app.asana.com", "GET /api/1.0/users/me", dict(data=dict(gid="213"))),
                ("app.asana.com", "GET /api/1.0/workspaces", dict(data=[dict(gid="555")], next_page=None)),
                ("app.asana.com", "GET /api/1.0/tasks", dict(next_page=None, data=[
                    dict(gid="720", name="Prune pear trees", completed=False, modified_at=WHEN,
                         assignee=dict(gid="213"), permalink_url="https://app.asana.com/0/555/720")])),
            ],
            expected="Prune pear trees"),
        "clickup": dict(
            job={}, replies=[
                ("api.clickup.com", "GET /api/v2/user", dict(user=user)),
                ("api.clickup.com", "GET /api/v2/team", dict(teams=[dict(id="823")])),
                ("api.clickup.com", "GET /api/v2/team/823/task", dict(last_page=True, tasks=[
                    dict(id="ab812", name="Repair the trellis", assignees=[user], date_updated=str(EPOCH * 1000),
                         status=dict(status="open"), url="https://app.clickup.com/t/ab812")])),
            ],
            expected="Repair the trellis"),
    }


def json_case(name, payload, expected, **job):
    return dict(job=job, file=(name, json.dumps(payload).encode()), expected=expected)


def export_cases():
    reading = dict(WebBookmarkUUID="garden-ref", URIDictionary=dict(title="Spring planting guide"),
                   ReadingList=dict(DateAdded=DATE.replace(tzinfo=None)), URLString="https://example.invalid/guide")
    branch = dict(root=dict(message=None), note=dict(parent="root", message=dict(
        author=dict(role="user"), content=dict(content_type="text", parts=["When do asters bloom?"]))))
    return {
        "telegram": json_case("result.json", dict(id=431, name="Orchard", type="private_group", messages=[
            {"id": 7, "type": "message", "date_unixtime": str(EPOCH), "from": "May", "text": "Label the planters"}]),
            "Label the planters"),
        "slack": json_case("2026-04-02.json", [
            dict(type="message", user="U921", ts=f"{EPOCH}.000218", text="Inspect the compost")],
            "Inspect the compost", chat="garden-team"),
        "whatsapp": dict(
            job=dict(timezone="UTC", date_order="dmy", chat="Garden club"),
            file=("garden.txt", b"[02/04/2026, 09:30:00] Robin: Bring the watering can\r\n"),
            expected="Bring the watering can"),
        "discord": json_case("channel.json", dict(channel=dict(id="734", name="forest"), messages=[
            dict(id="28", type="Default", author=dict(name="Rowan", isBot=False),
                 content="Collect pine cones", timestamp=WHEN)]), "Collect pine cones"),
        "chatgpt": json_case("conversations.json", [
            dict(conversation_id="thread-10", title="Garden", mapping=branch, current_node="note", create_time=EPOCH)],
            "When do asters bloom?"),
        "claude": json_case("conversations.json", [dict(uuid="thread-12", name="Soil", chat_messages=[
            dict(uuid="m-2", sender="human", created_at=WHEN, text="Explain loam soil")])], "Explain loam soil"),
        "spotify": json_case("Streaming_History_Audio.json", [
            dict(ts=WHEN, ms_played=123450, master_metadata_track_name="Fields at noon",
                 master_metadata_album_artist_name="Juniper", spotify_track_uri="spotify:track:fictional")],
            "Fields at noon"),
        "youtube": json_case("watch-history.json", [
            dict(time=WHEN, title="Watched Building a birdhouse", titleUrl="https://www.youtube.com/watch?v=abcdefghijk",
                 subtitles=[dict(name="Workshop")])], "Building a birdhouse"),
        "chrome": dict(
            job={}, file=("bookmarks.html", (f'<!DOCTYPE NETSCAPE-Bookmark-file-1>\n<DL><DT>'
                f'<A HREF="https://example.invalid/pond" ADD_DATE="{EPOCH}">Backyard pond</A></DL>').encode()),
            expected="Backyard pond"),
        "safari": dict(
            job={}, file=("Bookmarks.plist", plistlib.dumps({"Children": [reading]}, fmt=plistlib.FMT_BINARY)),
            expected="Spring planting guide"),
        "strava": dict(
            job={}, file=("activities.csv", ("Activity ID,Activity Date,Activity Name,Activity Type,Elapsed Time\n"
                                             f"772,{WHEN},Lakeside loop,Run,945\n").encode()),
            expected="Lakeside loop"),
    }


def cases():
    return live_cases() | work_cases() | export_cases()
