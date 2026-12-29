"""Synthetic service responses for the installed work, meetings and team readers."""
from datetime import datetime, timedelta, timezone


def cases():
    # Capture the clock once so a replay keeps identical upstream timestamps.
    now = datetime.now(timezone.utc).replace(microsecond=0)
    start = (now - timedelta(hours=3)).isoformat().replace("+00:00", "Z")
    end = (now - timedelta(hours=2)).isoformat().replace("+00:00", "Z")
    email = "river@example.invalid"
    member = "7f6b3988-6f85-47b8-8c36-a492839f4cda"
    workspace = "11cdb68e-1198-4a52-8614-0afa1aac213b"
    calendly_user = "https://api.calendly.com/users/TESTHOST"
    board = "85392"
    assignee = dict(id="78", persons_and_teams=[dict(kind="person", id="57")])
    task = dict(id="386", name="Update trail markers", updated_at=end, column_values=[assignee])
    client = dict(clientID="pos-synthetic-client", clientSecret="pos-synthetic-secret",
                  refreshToken="pos-synthetic-original")
    grant = dict(access_token="pos-synthetic-access", refresh_token="pos-synthetic-renewed", token_type="Bearer")
    author = dict(uuid="{" + member + "}")
    destination = dict(repository=dict(uuid="{" + workspace + "}"))
    site = "86734919-4424-4d49-8ca4-17c42def3415"
    person = dict(accountId="demo:314")
    base, table = "app12345678901234", "tbl12345678901234"

    return {
        "attio": dict(job=dict(account=member), expected="Confirm seed delivery", replies=[
            ("api.attio.com", f"GET /v2/workspace_members/{member}",
             dict(data=dict(id=dict(workspace_id=workspace, workspace_member_id=member)))),
            ("api.attio.com", "GET /v2/tasks", dict(data=[dict(
                id=dict(workspace_id=workspace, task_id="690f8c47-2ace-49b9-ae61-b8015c99d78b"),
                content_plaintext="Confirm seed delivery", created_at=start, is_completed=False,
                assignees=[dict(referenced_actor_type="workspace-member", referenced_actor_id=member)])])),
        ]),
        "calcom": dict(job={}, expected="Nursery consultation", replies=[
            ("api.cal.com", "GET /v2/me", dict(status="success", data=dict(id=52))),
            ("api.cal.com", "GET /v2/bookings", dict(status="success", data=[dict(
                uid="slot52", title="Nursery consultation", hosts=[dict(id=52)],
                status="accepted", start=start, end=end)])),
        ]),
        "calendly": dict(job={}, expected="Volunteer orientation", replies=[
            ("api.calendly.com", "GET /users/me", dict(resource=dict(uri=calendly_user))),
            ("api.calendly.com", "GET /scheduled_events", dict(collection=[dict(
                uri="https://api.calendly.com/scheduled_events/TESTRSVP", name="Volunteer orientation",
                start_time=start, end_time=end, status="active", event_memberships=[dict(user=calendly_user)])])),
        ]),
        "fathom": dict(job=dict(account=email), expected="Plant lavender in May", replies=[
            ("api.fathom.ai", "GET /external/v1/meetings", dict(items=[dict(
                recording_id=802, recorded_by=dict(email=email), created_at=end, title="Spring planning",
                recording_start_time=start, recording_end_time=end,
                default_summary=dict(markdown_formatted="Plant lavender in May"))])),
        ]),
        "monday": dict(job=dict(account=board), expected="Update trail markers", replies=[
            ("api.monday.com", "POST /v2", dict(data=dict(
                me=dict(id="57"), boards=[dict(id=board, columns=[dict(type="people", id="78")])]))),
            ("api.monday.com", "POST /v2", dict(data=dict(
                boards=[dict(id=board, items_page=dict(items=[task]))]))),
        ]),
        "pagerduty": dict(job={}, expected="Humidity sensor offline", replies=[
            ("api.pagerduty.com", "GET /users/me", dict(user=dict(id="PUSR52"))),
            ("api.pagerduty.com", "GET /incidents", dict(incidents=[dict(
                id="PINC42", status="acknowledged", title="Humidity sensor offline", created_at=start,
                assignments=[dict(assignee=dict(id="PUSR52"))], service=dict(summary="Weather station"))])),
        ]),
        "pipedrive": dict(job={}, expected="Arrange equipment rental", replies=[
            ("api.pipedrive.com", "GET /v1/users/me", dict(success=True, data=dict(
                id=81, company_id=87, company_domain="garden-demo"))),
            ("garden-demo.pipedrive.com", "GET /api/v2/activities", dict(success=True, data=[dict(
                id=55, owner_id=81, done=False, type="call", subject="Arrange equipment rental", update_time=end)])),
        ]),
        "sentry": dict(job=dict(account="garden"), expected="Irrigation timeout", replies=[
            ("sentry.io", "GET /api/0/", dict(user=dict(id="41", kind="user"))),
            ("sentry.io", "GET /api/0/organizations/garden/issues/", [dict(
                id="993", shortId="WATER-3", status="unresolved", level="error", title="Irrigation timeout",
                lastSeen=end, assignedTo=dict(id="41", type="user"))]),
        ]),
        "wrike": dict(job={}, expected="Repaint greenhouse", replies=[
            ("www.wrike.com", "GET /api/v4/contacts", dict(data=[dict(id="KU32", me=True)])),
            ("www.wrike.com", "GET /api/v4/tasks", dict(data=[dict(
                id="KT15", title="Repaint greenhouse", status="Active", updatedDate=end, responsibleIds=["KU32"])])),
        ]),
        "zoom": dict(job=client.copy(), expected="Composting workshop", replies=[
            ("zoom.us", "POST /oauth/token", grant.copy()),
            ("api.zoom.us", "GET /v2/users/me", dict(id="z-user")),
            ("api.zoom.us", "GET /v2/users/me/meetings", dict(meetings=[dict(
                type=2, id=23456, uuid="workshop+instance=", host_id="z-user", topic="Composting workshop",
                start_time=start, duration=60)])),
        ]),
        "webex": dict(job=client.copy(), expected="Fruit harvest review", replies=[
            ("webexapis.com", "POST /v1/access_token", grant.copy()),
            ("webexapis.com", "GET /v1/people/me", dict(id="webex-user", emails=[email])),
            ("webexapis.com", "GET /v1/meetings", dict(items=[dict(
                id="fruit-27", meetingType="meeting", state="ended", hostEmail=email,
                start=start, end=end, title="Fruit harvest review")])),
        ]),
        "bitbucket": dict(job=dict(resource="orchard/tools"), expected="Repair weather parser", replies=[
            ("api.bitbucket.org", "GET /2.0/user", author),
            ("api.bitbucket.org", "GET /2.0/repositories/orchard/tools/pullrequests", dict(values=[dict(
                id=38, author=author, destination=destination, state="MERGED", updated_on=end,
                title="Repair weather parser")])),
        ]),
        "dart": dict(job={}, expected="Check watering schedule", replies=[
            ("app.dartai.com", "GET /api/v0/public/me", dict(id="river-2", email=email, name="River")),
            ("app.dartai.com", "GET /api/v0/public/tasks/list", dict(results=[dict(
                id="water-8", assignee=email, status="Doing", dartboard="Summer",
                title="Check watering schedule", updatedAt=end)])),
        ]),
        "capsulecrm": dict(job={}, expected="Order garden tools", replies=[
            ("api.capsulecrm.com", "GET /api/v2/users/current", dict(user=dict(id=81))),
            ("api.capsulecrm.com", "GET /api/v2/tasks", dict(tasks=[dict(
                id=12, owner=dict(id=81), status="OPEN", description="Order garden tools", updatedAt=end)])),
        ]),
        "jira": dict(job=dict(account=email, resource=site), expected="Replace broken pump", replies=[
            ("api.atlassian.com", f"GET /ex/jira/{site}/rest/api/3/myself", person),
            ("api.atlassian.com", f"GET /ex/jira/{site}/rest/api/3/search/jql", dict(issues=[dict(
                id="31", key="WATER-31", fields=dict(assignee=person, summary="Replace broken pump",
                                                     updated=end, status=dict(name="Open")))])),
        ]),
        "confluence": dict(job=dict(account=email, resource=site), expected="Winter planting notes", replies=[
            ("api.atlassian.com", f"GET /ex/confluence/{site}/wiki/rest/api/user/current", person),
            ("api.atlassian.com", f"GET /ex/confluence/{site}/wiki/rest/api/search", dict(results=[dict(
                content=dict(id="33", type="page", status="current", title="Allotment",
                             history=dict(createdBy=person)), lastModified=end, excerpt="Winter planting notes")])),
        ]),
        "figma": dict(job=dict(resource="GardenMap"), expected="Move the compass north", replies=[
            ("api.figma.com", "GET /v1/me", dict(id="1245")),
            ("api.figma.com", "GET /v1/files/GardenMap/comments", dict(comments=[dict(
                id="39", file_key="GardenMap", created_at=start, user=dict(handle="River"),
                message="Move the compass north")])),
        ]),
        "airtable": dict(job=dict(resource=base, range=table), expected="Purple basil", replies=[
            ("api.airtable.com", "GET /v0/meta/whoami", dict(id="usr12345678901234")),
            ("api.airtable.com", f"GET /v0/{base}/{table}", dict(records=[dict(
                id="rec12345678901234", createdTime=start, fields=dict(Variety="Purple basil", Beds=4))])),
        ]),
    }
