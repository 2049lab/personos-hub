"""Read personal review statistics. A subject's counters are a snapshot of its progress."""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from http.client import HTTPSConnection
import json
import re
from urllib.parse import parse_qs, urlencode, urlsplit
from uuid import UUID

import publish


HOST = "api.wanikani.com"
STATS = "/v2/review_statistics"
TYPES = {"kanji": "汉字", "radical": "部首", "vocabulary": "词汇", "kana_vocabulary": "假名词汇"}
MAX_PAGES = 2
MAX_ITEMS = 100


def require(condition):
    if not condition:
        raise ValueError("Invalid WaniKani response or access grant.")


def number(value, minimum=1):
    require(type(value) is int and minimum <= value < 2 ** 63)
    return value


class Reader:
    def __init__(self, token):
        require(isinstance(token, str) and re.fullmatch(r"[!-~]{1,4096}", token))
        self.headers = {"Authorization": "Bearer " + token, "Wanikani-Revision": "20170710",
                        "Accept": "application/json", "User-Agent": "PersonOS-Hub (https://github.com/2049lab/personos-hub)"}

    def get(self, path, **params):
        target = path + ("?" + urlencode(params, safe=",") if params else "")
        with closing(HTTPSConnection(HOST, timeout=10)) as connection:
            connection.request("GET", target, headers=self.headers)
            with connection.getresponse() as response:
                require(response.status == 200)
                body = response.read(publish.MAX_BYTES + 1)
                require(len(body) <= publish.MAX_BYTES and not response.length)
        result = json.loads(body.decode("utf-8"), object_pairs_hook=publish.unique_fields)
        require(isinstance(result, dict) and "error" not in result and "errors" not in result)
        return result


def identity(api):
    profile = api.get("/v2/user")
    require(profile["object"] == "user")
    owner = UUID(profile["data"]["id"])
    require(owner.int != 0)
    plan = profile["data"]["subscription"]
    limit = number(plan["max_level_granted"])
    require(limit <= 60)
    if plan["type"] not in {"lifetime", "recurring"} or plan["active"] is not True:
        limit = min(limit, 3)
    return sha256(f"wanikani/{owner}".encode()).hexdigest(), limit


def page_data(page, limit):
    require(page["object"] == "collection")
    items = page["data"]
    require(isinstance(items, list) and len(items) <= limit)
    return items, page["pages"]["next_url"]


def cursor(url, previous):
    # Only carry forward the cursor. Rebuild the path and all filters locally.
    require(isinstance(url, str) and len(url) <= 4096)
    parts = urlsplit(url)
    require(parts.scheme == "https" and parts.netloc == HOST and parts.path == STATS and not parts.fragment)
    values = parse_qs(parts.query, keep_blank_values=True, max_num_fields=10).get("page_after_id", [])
    require(len(values) == 1 and re.fullmatch(r"[1-9][0-9]{0,18}", values[0]))
    value = number(int(values[0]))
    require(value > previous)
    return value


def statistics(api, now):
    since = now - timedelta(days=7)
    params = dict(updated_after=since.isoformat().replace("+00:00", "Z"), hidden="false")
    candidates = {}
    for _ in range(MAX_PAGES):
        items, following = page_data(api.get(STATS, **params), 500)
        for item in items:
            require(item["object"] == "review_statistic")
            data = item["data"]
            require(type(data["hidden"]) is bool)
            if data["hidden"]:
                continue
            stamp = datetime.fromisoformat(item["data_updated_at"])
            require(stamp.tzinfo is not None)
            if not since < stamp <= now:
                continue
            subject = number(data["subject_id"])
            kind = data["subject_type"]
            require(kind in TYPES and subject not in candidates)
            counts = tuple(number(data[key], 0) for key in
                           ("meaning_correct", "meaning_incorrect", "reading_correct", "reading_incorrect"))
            if any(counts):
                candidates[subject] = (stamp.astimezone(timezone.utc), kind, counts)
        if following is None:
            break
        require(items)
        params["page_after_id"] = cursor(following, params.get("page_after_id", 0))
    latest = sorted(candidates, key=lambda key: (candidates[key][0], key), reverse=True)
    return {key: candidates[key] for key in latest[:MAX_ITEMS]}


def labels(api, stats, limit):
    # Request only the selected IDs in the user's granted levels. Never fetch linked media.
    page = api.get("/v2/subjects", ids=",".join(map(str, stats)),
                   levels=",".join(map(str, range(1, limit + 1))), hidden="false")
    items, following = page_data(page, len(stats))
    require(following is None)
    result = {}
    for item in items:
        key = number(item["id"])
        require(key in stats and key not in result and item["object"] == stats[key][1])
        data = item["data"]
        require(number(data["level"]) <= limit and data["hidden_at"] is None)
        name = data["characters"]
        if name is None and item["object"] == "radical":
            name = f"#{key}"
        require(isinstance(name, str) and name.isprintable() and 0 < len(name.strip()) <= 80)
        result[key] = name.strip()
    return result


def collect(api, now):
    account, limit = identity(api)
    stats = statistics(api, now)
    if not stats:
        return []
    names = labels(api, stats, limit)
    rows = []
    for key, (stamp, kind, counts) in stats.items():
        if key not in names:
            continue  # The level and visibility filters may exclude an older item.
        title = f"{TYPES[kind]} · {names[key]}"
        lines = [title]
        for label, right, wrong in (("释义", *counts[:2]), ("读音", *counts[2:])):
            if right or wrong:
                lines.append(f"{label}累计答对 {right} 次，答错 {wrong} 次")
        rows.append(dict(source="wanikani", account=account, id=f"subject-{key}", title=title,
                         text="\n".join(lines), timestamp=stamp.isoformat(timespec="seconds")))
    return rows


def export(folder, token):
    rows = collect(Reader(token), datetime.now(timezone.utc))
    if not rows:
        return 0
    require(all(token not in field for row in rows for field in row.values()))
    payload = json.dumps(rows, ensure_ascii=False).encode()
    return publish.publish(folder / "wanikani.posfeed", payload)
