"""Bounded reads of personally scoped appointments, assignments and recorded meetings."""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timedelta, timezone
import hashlib
from http.client import HTTPSConnection
import json
import re
from urllib.parse import urlencode
from uuid import UUID

import publish


HOSTS = {
    "attio": "api.attio.com",
    "calcom": "api.cal.com",
    "calendly": "api.calendly.com",
    "fathom": "api.fathom.ai",
    "monday": "api.monday.com",
    "pagerduty": "api.pagerduty.com",
    "pipedrive": "api.pipedrive.com",
    "sentry": "sentry.io",
    "wrike": "www.wrike.com",
}


def require(ok):
    if not ok:
        raise ValueError("Check account, permissions and API response.")


def text(value):
    require(isinstance(value, str) and value.strip() and "\0" not in value)
    return value.strip()


def key(value):
    if type(value) is int and value > 0:
        return str(value)
    require(isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,180}", value))
    return value


def items(values, limit=100):
    require(isinstance(values, list) and len(values) <= limit and all(isinstance(v, dict) for v in values))
    return values


def stamp(value):
    when = datetime.fromisoformat(text(value))
    require(when.tzinfo is not None)
    return when.astimezone(timezone.utc)


def utc(when):
    return when.isoformat(timespec="seconds").replace("+00:00", "Z")


def row(identifier, title, when, *lines):
    name = "".join(c for c in " ".join(text(title).split()) if c.isprintable())
    if len(name.encode()) > 512:
        name = name.encode()[:509].decode(errors="ignore") + "…"
    return dict(id=identifier, title=name, timestamp=utc(when), text="\n".join(text(v) for v in lines if v))


class API:
    """One HTTPS request per call, without redirect handling, retries or remote paging links."""

    def __init__(self, slug, token):
        require(slug in HOSTS and isinstance(token, str) and re.fullmatch(r"[!-~]{1,4096}", token))
        self.slug = slug
        self.headers = {"Accept": "application/json", "User-Agent": "PersonOS-Hub"}
        if slug in ("fathom", "pipedrive"):
            self.headers["X-Api-Key" if slug == "fathom" else "x-api-token"] = token
        elif slug == "pagerduty":
            self.headers.update(Authorization="Token token=" + token, Accept="application/vnd.pagerduty+json;version=2")
        else:
            self.headers["Authorization"] = token if slug == "monday" else "Bearer " + token

    def request(self, path, *, company=None, graphql=None, **params):
        host = HOSTS[self.slug]
        headers = self.headers.copy()
        if company is not None:
            require(self.slug == "pipedrive" and re.fullmatch("[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", company))
            host = company + ".pipedrive.com"
        if self.slug == "calcom" and path == "/v2/bookings":
            headers["cal-api-version"] = "2026-05-01"
        if params:
            path += "?" + urlencode(params)
        body = None
        if graphql is not None:
            require(self.slug == "monday" and graphql.startswith("query "))
            headers["Content-Type"] = "application/json"
            body = json.dumps({"query": graphql}).encode()
        with closing(HTTPSConnection(host, timeout=10)) as conn:
            conn.request("POST" if body else "GET", path, headers=headers, body=body)
            with conn.getresponse() as response:
                require(response.status == 200)
                data = response.read(publish.MAX_BYTES + 1)
                require(len(data) <= publish.MAX_BYTES and not response.length)
        result = json.loads(data.decode(), object_pairs_hook=publish.unique_fields)
        if isinstance(result, dict):
            require(not result.get("error") and not result.get("errors") and result.get("success") is not False)
            if self.slug == "calcom":
                require(result["status"] == "success")
        return result


def scheduled(api, account, now):
    since, until = now - timedelta(days=7), now + timedelta(days=7)
    rows = []
    if api.slug == "calcom":
        owner = key(api.request("/v2/me")["data"]["id"])
        page = api.request("/v2/bookings", afterStart=utc(since), beforeEnd=utc(until), limit=100)
        for event in items(page["data"]):
            if not any(key(host["id"]) == owner for host in items(event["hosts"])):
                continue
            start, end = stamp(event["start"]), stamp(event["end"])
            if since <= start < end <= until:
                rows.append(row(key(event["uid"]), event["title"], start, text(event["status"]),
                                f"{utc(start)} – {utc(end)}"))
    else:
        user = api.request("/users/me")["resource"]["uri"]
        require(user.startswith("https://api.calendly.com/users/"))
        owner = key(user.removeprefix("https://api.calendly.com/users/"))
        page = api.request("/scheduled_events", user=user, min_start_time=utc(since), max_start_time=utc(until),
                           sort="start_time:desc", count=100)
        for event in items(page["collection"]):
            if not any(member["user"] == user for member in items(event["event_memberships"])):
                continue
            start, end = stamp(event["start_time"]), stamp(event["end_time"])
            if since <= start < until and end > start:
                uri = event["uri"]
                prefix = "https://api.calendly.com/scheduled_events/"
                require(uri.startswith(prefix))
                rows.append(row(key(uri.removeprefix(prefix)), event["name"], start, text(event["status"]),
                                f"{utc(start)} – {utc(end)}"))
    return owner, rows


def fathom(api, account, now):
    email = text(account).lower()
    require(len(email) <= 254 and re.fullmatch(r"[^\s@,;&]+@[^\s@,;&]+\.[^\s@,;&]+", email))
    since = now - timedelta(days=7)
    page = api.request("/external/v1/meetings", created_after=utc(since), include_summary="true",
                       include_transcript="false", **{"recorded_by[]": email})
    rows = []
    for meeting in items(page["items"], 10):
        require(text(meeting["recorded_by"]["email"]).lower() == email)
        start, end = stamp(meeting["recording_start_time"]), stamp(meeting["recording_end_time"])
        require(end >= start)
        if not since <= stamp(meeting["created_at"]) <= now or end > now:
            continue
        summary = meeting.get("default_summary")
        rows.append(row(key(meeting["recording_id"]), meeting.get("title") or meeting.get("meeting_title") or "Fathom",
                        start, f"{utc(start)} – {utc(end)}", summary["markdown_formatted"] if summary else None))
    return email, rows


def pagerduty(api, account, now):
    owner = key(api.request("/users/me")["user"]["id"])
    since = now - timedelta(days=30)
    page = api.request("/incidents", **{"user_ids[]": owner}, since=utc(since), until=utc(now),
                       sort_by="created_at:desc", limit=100)
    rows = []
    for incident in items(page["incidents"]):
        require(any(key(v["assignee"]["id"]) == owner for v in items(incident["assignments"])))
        require(incident["status"] in ("triggered", "acknowledged"))
        created = stamp(incident["created_at"])
        if since <= created <= now:
            rows.append(row(key(incident["id"]), incident["title"], created, incident["status"],
                            incident.get("urgency"), incident["service"]["summary"]))
    return owner, rows


def sentry(api, account, now):
    org = text(account).lower()
    require(re.fullmatch("[a-z0-9][a-z0-9_-]{0,127}", org))
    user = api.request("/api/0/")["user"]
    require(user.get("kind", "user") == "user")
    owner = key(user["id"])
    page = api.request(f"/api/0/organizations/{org}/issues/", query="is:unresolved assigned:me",
                       statsPeriod="14d", sort="date", per_page=100)
    rows = []
    for issue in items(page):
        assigned = issue["assignedTo"]
        require(assigned["type"] == "user" and key(assigned["id"]) == owner and issue["status"] == "unresolved")
        rows.append(row(key(issue["id"]), issue["title"], stamp(issue["lastSeen"]), issue["shortId"],
                        issue["status"], issue["level"]))
    return org + "/" + owner, rows


def wrike(api, account, now):
    contact, = items(api.request("/api/v4/contacts", me="true")["data"], 1)
    require(contact.get("me", True) is True)
    owner = key(contact["id"])
    page = api.request("/api/v4/tasks", responsibles=json.dumps([owner]), fields='["responsibleIds"]',
                       sortField="UpdatedDate", sortOrder="Desc", pageSize=100)
    rows = []
    for task in items(page["data"]):
        require(isinstance(task["responsibleIds"], list) and owner in task["responsibleIds"])
        rows.append(row(key(task["id"]), task["title"], stamp(task["updatedDate"]),
                        text(task["status"]), task.get("importance")))
    return owner, rows


def pipedrive(api, account, now):
    profile = api.request("/v1/users/me")["data"]
    owner = key(profile["id"])
    domain = profile["company_domain"].lower()
    page = api.request("/api/v2/activities", company=domain, owner_id=owner, sort_by="update_time",
                       sort_direction="desc", limit=100)
    rows = []
    for activity in items(page["data"]):
        if activity.get("is_deleted"):
            continue
        require(key(activity["owner_id"]) == owner and type(activity["done"]) is bool)
        rows.append(row(key(activity["id"]), activity["subject"], stamp(activity["update_time"]),
                        activity["type"], "Done" if activity["done"] else "Open", activity.get("due_date")))
    return (key(profile["company_id"]) if profile.get("company_id") else domain) + "/" + owner, rows


def attio(api, account, now):
    member = str(UUID(text(account)))
    identity = api.request("/v2/workspace_members/" + member)["data"]["id"]
    require(identity["workspace_member_id"] == member)
    workspace = key(identity["workspace_id"])
    page = api.request("/v2/tasks", assignee=member, sort="created_at:desc", limit=100)
    rows = []
    for task in items(page["data"]):
        require(task["id"]["workspace_id"] == workspace and type(task["is_completed"]) is bool)
        require(any(a["referenced_actor_type"] == "workspace-member" and a["referenced_actor_id"] == member
                    for a in items(task["assignees"])))
        rows.append(row(key(task["id"]["task_id"]), task["content_plaintext"], stamp(task["created_at"]),
                        task["content_plaintext"], "Completed" if task["is_completed"] else "Open",
                        task.get("deadline_at")))
    return workspace + "/" + member, rows


def monday(api, account, now):
    board = text(account)
    require(re.fullmatch("[1-9][0-9]{0,19}", board))
    # Both GraphQL literals are restricted to identifier characters before interpolation.
    profile = api.request("/v2", graphql='query { me { id } boards(ids: "' + board + '") { id columns { id type } } }')
    owner = key(profile["data"]["me"]["id"])
    schema, = items(profile["data"]["boards"], 1)
    require(key(schema["id"]) == board)
    people = [key(c["id"]) for c in items(schema["columns"], 1000) if c["type"] == "people"]
    require(people)
    column = people[0]
    query = """query {
      boards(ids: "%s") {
        id
        items_page(limit: 100, query_params: {
          rules: [{column_id: "%s", compare_value: ["assigned_to_me"], operator: any_of}]
        }) {
          items {
            id name updated_at
            column_values(ids: ["%s"]) { id ... on PeopleValue { persons_and_teams { id kind } } }
          }
        }
      }
    }""" % (board, column, column)
    result, = items(api.request("/v2", graphql=query)["data"]["boards"], 1)
    require(key(result["id"]) == board)
    rows = []
    for task in items(result["items_page"]["items"]):
        assignment, = items(task["column_values"], 1)
        require(assignment["id"] == column)
        if any(v["kind"] == "person" and key(v["id"]) == owner for v in items(assignment["persons_and_teams"])):
            rows.append(row(board + "/" + key(task["id"]), task["name"], stamp(task["updated_at"]),
                            task["name"], "Board " + board))
    return owner, rows


COLLECT = {"attio": attio, "calcom": scheduled, "calendly": scheduled, "fathom": fathom, "monday": monday,
           "pagerduty": pagerduty, "pipedrive": pipedrive, "sentry": sentry, "wrike": wrike}


def export(slug, folder, token, account=None):
    """The host stages each run separately. Publish once, after every record passes validation."""
    api = API(slug, token)
    require(account is None or (isinstance(account, str) and token not in account))
    owner, rows = COLLECT[slug](api, account, datetime.now(timezone.utc))
    if not rows:
        return 0
    identity = hashlib.sha256((slug + "/" + owner).encode()).hexdigest()
    for record in rows:
        require(all(token not in value for value in record.values()))
        record.update(source=slug, account=identity)
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    return publish.publish(folder / (slug + ".posfeed"), data)
