"""Synthetic host grants and ordered HTTPS responses for personal and office readers."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from hashlib import sha256


def graph_case(start, end):
    """The host authenticates first and gives the worker a bearer token and hashed user ID."""
    host = "graph.microsoft.com"
    owner = "146baea2-9685-4150-b745-e90ae211fee0"
    chat = "19:gardening@thread.v2"

    def page(path, *records):
        return host, "GET /v1.0/me/" + path, {"value": list(records)}

    def meeting_time(instant):
        return dict(dateTime=(instant + timedelta(days=1)).replace(tzinfo=None).isoformat(), timeZone="UTC")

    stamp = start.isoformat()
    return dict(
        job=dict(account=sha256(owner.encode()).hexdigest(), channel=chat,
                 feeds="calendar,contacts,drive,mail,notes,planner,teams,todo"),
        replies=[
            (host, "GET /v1.0/me?$select=id", dict(id=owner)),
            page("calendarView?", dict(id="event1", subject="Orchard workshop", isCancelled=False,
                                       start=meeting_time(start), end=meeting_time(end))),
            page("contacts?", dict(id="contact1", displayName="Avery Green", lastModifiedDateTime=stamp)),
            page("drive/root/children?", dict(id="drive1", name="Seed catalog.pdf", file={"mimeType": "application/pdf"},
                                              lastModifiedDateTime=stamp)),
            page("mailFolders/inbox/messages?", {"id": "mail1", "subject": "Seedling delivery",
                                                "receivedDateTime": stamp,
                                                "from": {"emailAddress": {"name": "Greenhouse"}}}),
            page("onenote/pages?", dict(id="page1", title="Basil experiments", lastModifiedDateTime=stamp)),
            page("planner/tasks?", dict(id="plan1", title="Rebuild raised beds", percentComplete=25,
                                        createdDateTime=stamp)),
            page("chats/19%3Agardening%40thread.v2/messages?", dict(
                id="17155000", chatId=chat, messageType="message", createdDateTime=stamp,
                body=dict(contentType="html", content="<p>Bring the pruning shears</p>"))),
            page("todo/lists?", dict(id="shopping", wellknownListName="none"),
                 dict(id="default-tasks", wellknownListName="defaultList")),
            page("todo/lists/default-tasks/tasks?", dict(id="todo1", title="Label herb pots", status="notStarted",
                                                        lastModifiedDateTime=stamp)),
        ],
        expected=["Orchard workshop", "Avery Green", "Seed catalog.pdf", "Seedling delivery",
                  "Basil experiments", "Rebuild raised beds", "Bring the pruning shears", "Label herb pots"],
    )


def zoho_case(start, end):
    calendar = "calendar.zoho.com"
    millis = str(int(start.timestamp()) * 1000)

    def mail(path, data):
        return "mail.zoho.com", "GET /api/" + path, dict(status=dict(code=200, description="success"), data=data)

    return dict(
        job=dict(account="sample-zoho-owner", clientID="fixture-client-zoho", clientSecret="fixture-secret-zoho",
                 refreshToken="fixture-refresh-zoho", feeds="calendar,mail,notes,tasks"),
        replies=[
            ("accounts.zoho.com", "POST /oauth/v2/token", dict(
                access_token="fixture-access-zoho", api_domain="https://www.zohoapis.com",
                expires_in=3600, token_type="Bearer",
                scope="ZohoCalendar.calendar.READ ZohoCalendar.event.READ ZohoMail.accounts.READ "
                      "ZohoMail.folders.READ ZohoMail.messages.READ ZohoMail.notes.READ ZohoMail.tasks.READ")),
            (calendar, "GET /api/v1/calendars?category=own", dict(calendars=[
                dict(uid="personal01", timezone="UTC", isdefault=True, privilege="owner")])),
            (calendar, "GET /api/v1/calendars/personal01/events?", dict(events=[
                dict(uid="workshop@example.invalid", caluid="personal01", title="Ceramics workshop",
                     dateandtime=dict(start=start.strftime("%Y%m%dT%H%M%S+0000"),
                                      end=end.strftime("%Y%m%dT%H%M%S+0000")))])),
            mail("accounts", [dict(type="ZOHO_ACCOUNT", accountId="810")]),
            mail("accounts/810/folders", [dict(folderId="820", folderType="Inbox", path="/test"),
                                          dict(folderId="821", folderType="Inbox", path="/Inbox")]),
            mail("accounts/810/messages/view?folderId=821", [
                dict(folderId="821", messageId="830", subject="Kiln availability", receivedTime=millis,
                     fromAddress="studio@example.invalid")]),
            mail("notes/me?", dict(list=[dict(namespaceId="840", entityId="850", modifiedTime=millis,
                                              title="Recipe notes", content="Celadon glaze ratio")])),
            mail("tasks/me?", dict(tasks=[dict(namespaceId="840", id="860", title="Order stoneware clay",
                                               modifiedTime=start.isoformat(), status="In Progress")])),
        ],
        expected=["Ceramics workshop", "Kiln availability", "Celadon glaze ratio", "Order stoneware clay"],
    )


def cases():
    # Capture one completed interval inside the rolling windows for both the initial and replay runs.
    start = datetime.now(timezone.utc).replace(microsecond=0) - timedelta(hours=2)
    end = start + timedelta(minutes=18)
    stamp, stop = start.isoformat(), end.isoformat()
    day = start.date().isoformat()
    link = "https://example.invalid/garden"
    return {
        "clockify": dict(job={}, replies=[
            ("api.clockify.me", "GET /api/v1/user", dict(id="c41", activeWorkspace="w12")),
            ("api.clockify.me", "GET /api/v1/workspaces/w12/user/c41/time-entries?", [
                dict(id="t31", userId="c41", workspaceId="w12", description="Pond measurements",
                     timeInterval=dict(start=stamp, end=stop))]),
        ], expected="Pond measurements"),
        "eventbrite": dict(job={}, replies=[
            ("www.eventbriteapi.com", "GET /v3/users/me/", dict(id="103")),
            ("www.eventbriteapi.com", "GET /v3/users/103/orders/?expand=event", dict(orders=[
                dict(id="104", created=stamp, event_id="105", status="placed", event=dict(
                    id="105", name=dict(text="Meadow festival"), start=dict(utc=(start + timedelta(days=2)).isoformat())))])),
        ], expected="Meadow festival"),
        "exist": dict(job={}, replies=[
            ("exist.io", "GET /api/2/accounts/profile/", dict(username="sample-runner", timezone="UTC")),
            ("exist.io", "GET /api/2/attributes/with-values/?", dict(results=[
                dict(name="steps", template="steps", values=[dict(date=day, value=7409)])])),
        ], expected="Steps 7409"),
        "githubnotifications": dict(job={}, replies=[
            ("api.github.com", "GET /user", dict(id=501)),
            ("api.github.com", "GET /notifications?", [
                dict(id="502", unread=True, reason="mention", updated_at=stamp,
                     subject=dict(type="Issue", title="Review irrigation timer"),
                     repository=dict(full_name="sample/garden"))]),
        ], expected="Review irrigation timer"),
        "harvest": dict(job={}, replies=[
            ("id.getharvest.com", "GET /api/v2/accounts", dict(user=dict(id=601), accounts=[
                dict(id=602, product="harvest")])),
            ("api.harvestapp.com", "GET /v2/users/me", dict(id=603)),
            ("api.harvestapp.com", "GET /v2/time_entries?user_id=603", dict(time_entries=[
                dict(id=604, user=dict(id=603), spent_date=day, updated_at=stop, is_running=False, hours=0.3,
                     project=dict(name="Landscape"), task=dict(name="Survey"), notes="Map the hedgerow")])),
        ], expected="Map the hedgerow"),
        "huggingface": dict(job={}, replies=[
            ("huggingface.co", "GET /api/whoami-v2", dict(id="a" * 24, type="user", name="sample-reader")),
            ("huggingface.co", "GET /api/collections?owner=sample-reader", [
                dict(owner=dict(_id="a" * 24, type="user"), slug="sample-reader/flowers-" + "b" * 24,
                     lastUpdated=stamp, title="Flower classifiers", items=[dict(type="model", id="sample/iris")])]),
        ], expected="Flower classifiers"),
        "linkhut": dict(job=dict(account="sample-bookmarks"), replies=[
            ("api.ln.ht", "GET /v1/posts/recent?", dict(posts=[
                dict(hash="c" * 32, time=stamp, href=link, description="Alpine planting", tags="spring")])),
        ], expected="Alpine planting"),
        "microsoft-365": graph_case(start, end),
        "pinboard": dict(job=dict(token="sample:pos-test-token-928531"), replies=[
            ("api.pinboard.in", "GET /v1/posts/recent?", dict(user="sample", posts=[
                dict(hash="d" * 32, time=stamp, href=link, description="Native grasses", extended="Water weekly")])),
        ], expected="Native grasses"),
        "pushbullet": dict(job={}, replies=[
            ("api.pushbullet.com", "GET /v2/users/me", dict(iden="u84")),
            ("api.pushbullet.com", "GET /v2/pushes?", dict(pushes=[
                dict(iden="p42", active=True, type="note", direction="self", sender_iden="u84", receiver_iden="u84",
                     created=start.timestamp(), title="Reminder", body="Move the lemon tree")])),
        ], expected="Move the lemon tree"),
        "raindrop": dict(job={}, replies=[
            ("api.raindrop.io", "GET /rest/v1/user", dict(user=dict(_id=711))),
            ("api.raindrop.io", "GET /rest/v1/raindrops/0?", dict(items=[
                dict(_id=712, creatorRef=dict(_id=711), title="Autumn bulbs", created=stamp, link=link,
                     tags=["seasonal"], note="Plant in October")])),
        ], expected="Autumn bulbs"),
        "readwise": dict(job=dict(account="sample-library"), replies=[
            ("readwise.io", "GET /api/v2/highlights/?updated__gt=", dict(results=[
                dict(id=320, text="Poppy seeds", note="Sow before frost", highlighted_at=None, created_at=stamp)])),
        ], expected="Sow before frost"),
        "readwisereader": dict(job=dict(account="sample-library"), replies=[
            ("readwise.io", "GET /api/v3/list/?category=article", dict(results=[
                dict(id="article1", title="Espalier techniques", category="article", location="later",
                     saved_at=stamp, source_url=link)])),
        ], expected="Espalier techniques"),
        "splitwise": dict(job={}, replies=[
            ("secure.splitwise.com", "GET /api/v3.0/get_current_user", dict(user=dict(id=401))),
            ("secure.splitwise.com", "GET /api/v3.0/get_expenses?", dict(expenses=[
                dict(id=402, description="Community garden supplies", date=stamp, currency_code="USD", users=[
                    dict(user_id=403, paid_share="0.00", owed_share="5.00"),
                    dict(user_id=401, paid_share="13.50", owed_share="8.50")])])),
        ], expected="My share 8.50 USD"),
        "toggl": dict(job={}, replies=[
            ("api.track.toggl.com", "GET /api/v9/me", dict(id=901)),
            ("api.track.toggl.com", "GET /api/v9/me/time_entries?", [
                dict(id=902, user_id=901, start=stamp, stop=stop, duration=1080, description="Design patio border")]),
        ], expected="Design patio border"),
        "wakatime": dict(job=dict(account="sample-coder"), replies=[
            ("api.wakatime.com", "GET /api/v1/users/current/summaries?", dict(data=[
                dict(range=dict(date=day, start=day + "T00:00:00Z"), grand_total=dict(total_seconds=1080),
                     languages=[dict(name="Swift", total_seconds=1080)])])),
        ], expected="Swift · 1080 s"),
        "zoho-office": zoho_case(start, end),
    }
