"""Read only the selected notebook or deck, using fixed loopback APIs."""
from __future__ import annotations

from datetime import datetime, timezone
from heapq import nlargest
from html.parser import HTMLParser
from http import client
import json
import re
import time
from urllib.parse import urlencode

from publish import unique_fields

MAX_REPLY = 16 * 1024 * 1024
BOX_ID = re.compile(r"[0-9]{14}-[0-9a-z]{7}")
JOPLIN_ID = re.compile(r"[0-9a-f]{32}")


def request(port, path, payload=None, headers=None):
    connection = client.HTTPConnection("127.0.0.1", port, timeout=8)
    try:
        body = None if payload is None else json.dumps(payload).encode()
        connection.request("GET" if body is None else "POST", path, body=body,
                           headers=headers or {"Content-Type": "application/json"})
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError()
        data = response.read(MAX_REPLY + 1)
        if len(data) > MAX_REPLY or response.length:
            raise ValueError()
        return data if path == "/ping" else json.loads(data, object_pairs_hook=unique_fields)
    finally:
        connection.close()


def positive(value):
    if type(value) is not int or value <= 0:
        raise ValueError()
    return value


def instant(milliseconds):
    return datetime.fromtimestamp(positive(milliseconds) // 1000, timezone.utc).isoformat()


def notebook(entries, selector, name_field, id_format):
    matches = [entry for entry in entries if selector in (entry["id"], entry[name_field])]
    if len(matches) != 1 or not id_format.fullmatch(matches[0]["id"]):
        raise ValueError()
    return matches[0]


def siyuan(selector, token):
    def query(endpoint, **params):
        reply = request(6806, "/api/" + endpoint, params,
                        {"Content-Type": "application/json", "Authorization": "Token " + token})
        if type(reply["code"]) is not int or reply["code"] != 0:
            raise ValueError()
        return reply["data"]

    book = notebook(query("notebook/lsNotebooks")["notebooks"], selector, "name", BOX_ID)
    if book["closed"] is not False:
        raise ValueError()
    # Only a server-returned, syntactically verified notebook ID can enter this fixed SELECT.
    box = book["id"]
    sql = ("SELECT id,box,content,updated FROM blocks WHERE type='d' AND box='" + box +
           "' ORDER BY updated DESC,id DESC LIMIT 30")
    docs = query("query/sql", stmt=sql, mode="readonly")
    if not isinstance(docs, list) or len(docs) > 30:
        raise ValueError()
    rows = []
    for doc in docs:
        if doc["box"] != box or not BOX_ID.fullmatch(doc["id"]):
            raise ValueError()
        stamp = datetime.strptime(doc["updated"], "%Y%m%d%H%M%S").astimezone(timezone.utc)
        block = query("block/getBlockKramdown", id=doc["id"])
        if block["id"] != doc["id"]:
            raise ValueError()
        rows.append((doc["id"], doc["content"], block["kramdown"], stamp.isoformat()))
    # Do not publish a document moved out of the selected notebook mid-run.
    if docs and query("query/sql", stmt=sql, mode="readonly") != docs:
        raise ValueError()
    return box, rows


def private(entry):
    return (entry["deleted_time"] == 0 and entry["encryption_applied"] == 0
            and entry["is_shared"] == 0 and not entry["share_id"])


def joplin(selector, token):
    if request(41184, "/ping") != b"JoplinClipperServer":
        raise ValueError()

    def get(path, **params):
        result = request(41184, path + "?" + urlencode(dict(params, token=token)))
        if not isinstance(result["items"], list) or len(result["items"]) > params["limit"]:
            raise ValueError()
        return result

    common = "id,title,deleted_time,encryption_applied,is_shared,share_id"
    folders = []
    for page in range(1, 11):
        result = get("/folders", fields=common, limit=100, page=page, order_by="id", order_dir="ASC")
        folders.extend(result["items"])
        if result.get("has_more", False) is False:
            break
        if result["has_more"] is not True:
            raise ValueError()
    else:
        raise ValueError()
    folder = notebook(folders, selector, "title", JOPLIN_ID)
    if not private(folder):
        raise ValueError()
    fields = common + ",parent_id,body,updated_time,is_todo,todo_due,todo_completed,is_conflict,markup_language"
    notes = get("/folders/" + folder["id"] + "/notes", fields=fields,
                order_by="updated_time", order_dir="DESC", limit=50)
    rows = []
    for item in notes["items"]:
        if item["parent_id"] != folder["id"] or not JOPLIN_ID.fullmatch(item["id"]):
            raise ValueError()
        # Older desktop versions reject is_locked as a field. Current versions mask the body.
        if (not private(item) or item["is_conflict"] or item.get("is_locked")
                or item["body"] == "The content of this note is locked"):
            continue
        body = plain_text(item["body"]) if item["markup_language"] == 2 else item["body"]
        if item["is_todo"]:
            state = "[x]" if item["todo_completed"] else "[ ]"
            lines = [f"- {state} {item['title']}"]
            if item["todo_due"]:
                lines.append("Due " + instant(item["todo_due"]))
            if item["todo_completed"]:
                lines.append("Completed " + instant(item["todo_completed"]))
            body = "\n".join(lines + [body]).strip()
        rows.append((item["id"], item["title"], body, instant(item["updated_time"])))
    return folder["id"], rows


class CardText(HTMLParser):
    """Read literal text without rendering templates, loading media or evaluating scripts."""

    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.hidden:
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def plain_text(value):
    parser = CardText()
    parser.feed(value)
    parser.close()
    return " ".join(re.sub(r"\[sound:[^\]]*\]", "", " ".join(parser.parts)).split())


def card_fields(card):
    fields = sorted(card["fields"].items(), key=lambda pair: pair[1]["order"])
    values = [(name, plain_text(field["value"])) for name, field in fields]
    return [f"{name}: {value}" for name, value in values if value]


def anki(selector, token):
    def call(action, **params):
        data = dict(action=action, version=6, params=params)
        if token:
            data.update(key=token)
        reply = request(8765, "/", data)
        if reply["error"] is not None:
            raise ValueError()
        return reply["result"]

    profile = call("getActiveProfile")
    if not isinstance(profile, str) or not profile.strip():
        raise ValueError()
    deck = positive(call("deckNamesAndIds")[selector])
    # Numeric did excludes children and leaves free-form names out of the search expression.
    ids = call("findCards", query=f"did:{deck} rated:7")
    if not isinstance(ids, list) or len(ids) > 10_000 or len({positive(x) for x in ids}) != len(ids):
        raise ValueError()
    if len(ids) > 100:
        times = {positive(item["cardId"]): positive(item["mod"]) for item in call("cardsModTime", cards=ids)}
        if times.keys() != set(ids):
            raise ValueError()
        ids = sorted(ids, key=lambda key: (times[key], key), reverse=True)[:100]

    rows = []
    if ids:
        info = call("cardsInfo", cards=ids, fields=["cardId", "fields", "deckName"])
        cards = {positive(card["cardId"]): card for card in info}
        if set(ids) != cards.keys() or len(info) != len(cards) or any(
                card["deckName"] != selector for card in cards.values()):
            raise ValueError()
        history = call("getReviewsOfCards", cards=ids)
        if history.keys() != {str(key) for key in ids}:
            raise ValueError()
        now = int(time.time() * 1000)

        def reviews():
            for key in ids:
                for review in history[str(key)]:
                    stamp = positive(review["id"])
                    rating = review["ease"]
                    if now - 7 * 86400000 <= stamp <= now and type(rating) is int and 1 <= rating <= 4:
                        yield stamp, key, rating

        fields = {key: card_fields(cards[key]) for key in ids}
        for stamp, key, rating in nlargest(200, reviews()):
            result = ("", "Again", "Hard", "Good", "Easy")[rating]
            text = "\n".join([f"Review: {result}", *fields[key]])
            if len(text.encode()) <= 256 * 1024:
                rows.append((str(stamp), selector, text, instant(stamp)))
    if call("getActiveProfile") != profile or call("deckNamesAndIds").get(selector) != deck:
        raise ValueError()
    return f"{profile}\0{deck}", rows


def read_notebook(source, selector, token):
    readers = {"siyuan": siyuan, "joplin": joplin, "anki": anki}
    if (not isinstance(selector, str) or not selector.strip() or not isinstance(token, str)
            or (source != "anki" and not token.strip()) or any(ord(c) < 32 for c in token)):
        raise ValueError()
    return readers[source](selector, token)
