"""A narrow Streamable HTTP MCP reader. Never execute a server-selected tool or follow links."""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from http.client import HTTPSConnection
import json
import re

import publish

MAX_RESPONSE = 2 * 1024 * 1024


def require(condition):
    if not condition:
        raise ValueError("Unsupported note service response.")


def decode(value):
    return json.loads(value, object_pairs_hook=publish.unique_fields)


def message(response, request_id):
    """Read a single RPC response. SSE connections may remain open after the matching event."""
    content_type = response.getheader("Content-Type", "").split(";", 1)[0].strip().lower()
    if content_type == "application/json":
        payload = response.read(MAX_RESPONSE + 1)
        require(len(payload) <= MAX_RESPONSE and not response.length)
        return decode(payload.decode("utf-8"))
    require(content_type == "text/event-stream")
    budget = MAX_RESPONSE
    data = []
    while budget > 0:
        line = response.readline(budget + 1)
        require(line and len(line) <= budget)
        budget -= len(line)
        line = line.rstrip(b"\r\n")
        if line.startswith(b"data:"):
            data.append(line[5:].lstrip(b" "))
        elif not line and data:
            event = decode(b"\n".join(data).decode("utf-8"))
            data.clear()
            if event.get("id") == request_id:
                return event
    raise ValueError("No complete note service reply.")


class Session:
    def __init__(self, token):
        self.headers = {
            "User-Agent": "PersonOS-Hub (https://github.com/2049lab/personos-hub)",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": "Bearer " + token,
        }

    def call(self, method, params, request_id=None):
        payload = dict(jsonrpc="2.0", method=method, params=params)
        if request_id is not None:
            payload["id"] = request_id
        with closing(HTTPSConnection("flomoapp.com", timeout=12)) as conn:
            conn.request("POST", "/mcp", body=json.dumps(payload).encode(), headers=self.headers)
            with conn.getresponse() as response:
                if request_id is None:
                    require(response.status == 202)
                    return
                require(response.status == 200)
                envelope = message(response, request_id)
                require(envelope.get("jsonrpc") == "2.0" and "error" not in envelope
                        and envelope.get("id") == request_id and isinstance(envelope.get("result"), dict))
                if method == "initialize":
                    session = response.getheader("Mcp-Session-Id")
                    if session is not None:
                        require(re.fullmatch(r"[!-~]{1,1024}", session))
                        self.headers["Mcp-Session-Id"] = session
                return envelope["result"]

    def search(self, start, end):
        hello = self.call("initialize", dict(protocolVersion="2025-06-18", capabilities={},
                          clientInfo=dict(name="PersonOS", version="0.1.0")), "1")
        version = hello["protocolVersion"]
        require(version in {"2025-03-26", "2025-06-18", "2025-11-25"} and "tools" in hello["capabilities"])
        self.headers["MCP-Protocol-Version"] = version
        self.call("notifications/initialized", {})
        tools = self.call("tools/list", {}, "2")["tools"]
        matches = [tool for tool in tools if tool["name"] == "memo_search"]
        require(len(matches) == 1)
        schema = matches[0]["inputSchema"]
        arguments = dict(start_date=start.isoformat(), end_date=end.isoformat(), limit=20)
        require(schema["type"] == "object" and set(schema.get("required", [])) <= arguments.keys())
        fields = schema["properties"]
        for date in ("start_date", "end_date"):
            require(fields[date]["type"] == "string")
        limit = fields["limit"]
        require(limit["type"] in {"integer", "number"} and limit.get("minimum", 0) <= 20 <= limit.get("maximum", 20))
        return self.call("tools/call", dict(name="memo_search", arguments=arguments), "3")


def memos(result):
    require(result.get("isError", False) is False)
    if "structuredContent" in result:
        page = result["structuredContent"]
    else:
        part, = result["content"]
        require(part["type"] == "text")
        page = decode(part["text"])
    if isinstance(page, dict):
        require(not page.get("error") and not page.get("errors") and page.get("success", True) is True)
        key, = page.keys() & {"memos", "data", "results"}
        page = page[key]
    require(isinstance(page, list) and len(page) <= 20)
    return page


class Text(HTMLParser):
    """Keep note text, dropping markup and attachment attributes."""
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def recent(token, now):
    today = now.astimezone().date()
    start = today - timedelta(days=6)
    session = Session(token)
    rows = []
    for memo in memos(session.search(start, today)):
        key = memo.get("slug") or memo.get("id")
        require(type(key) in (str, int) and re.fullmatch(r"[0-9A-Za-z_-]{1,128}", str(key)))
        created = memo["created_at"]
        require(isinstance(created, str) and len(created) >= 16)
        # For timestamps without an offset, astimezone() uses the Mac's local time zone.
        stamp = datetime.fromisoformat(created).astimezone()
        if not start <= stamp.date() <= today or memo.get("deleted_at"):
            continue
        require(isinstance(memo["content"], str))
        parser = Text()
        parser.feed(memo["content"])
        parser.close()
        text = "".join(c for c in " ".join(" ".join(parser.parts).split()) if c.isprintable()).strip()[:2048]
        if text:
            rows.append(dict(id=str(key), title=text[:100], text=text,
                             timestamp=stamp.astimezone(timezone.utc).isoformat(timespec="seconds")))
    session_id = session.headers.get("Mcp-Session-Id")
    if session_id:
        require(session_id not in json.dumps(rows, ensure_ascii=False))
    return rows
