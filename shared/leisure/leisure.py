"""Recent plays, collection progress and puzzle attempts from the token owner's account."""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from http.client import HTTPSConnection
import json
from pathlib import Path
import re
from urllib.parse import quote

import publish


def require(condition):
    if not condition:
        raise ValueError("Invalid connection or service response.")


def string(value):
    require(isinstance(value, str) and value.strip() and "\0" not in value)
    return value.strip()


def username(value):
    require(string(value) == value and 1 <= len(value) <= 128 and value.isprintable())
    require(value not in {".", ".."} and "/" not in value and "\\" not in value)
    return value


def number(value, minimum=0):
    require(type(value) is int and value >= minimum)
    return value


def page(value):
    require(isinstance(value, list) and len(value) <= 50 and all(isinstance(v, dict) for v in value))
    return value


def record(key, title, instant, *parts):
    require(instant.tzinfo is not None)
    timestamp = instant.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    heading = "".join(c for c in " ".join(title.split()) if c.isprintable())
    if len(heading.encode()) > 512:
        heading = heading.encode()[:509].decode(errors="ignore") + "…"
    return dict(id=key, title=heading, timestamp=timestamp, text="\n".join((title, *parts)))


def parse(raw):
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=publish.unique_fields)
    require(isinstance(data, dict) and "error" not in data)
    return data


def get(host, path, authorization, *, lines=False):
    headers = {
        "Authorization": authorization,
        "Accept": "application/x-ndjson" if lines else "application/json",
        "User-Agent": "2049lab/PersonOS-Hub/0.1.0 (https://github.com/2049lab/personos-hub)",
    }
    with closing(HTTPSConnection(host, timeout=10)) as connection:
        connection.request("GET", path, headers=headers)
        with connection.getresponse() as response:
            require(response.status == 200)
            raw = response.read(publish.MAX_BYTES + 1)
            require(len(raw) <= publish.MAX_BYTES and not response.length)
    if not lines:
        return parse(raw)
    rows = []
    for line in raw.split(b"\n"):
        if line.strip():
            require(len(rows) < 50)
            rows.append(parse(line))
    return rows


def listens(token):
    host = "api.listenbrainz.org"
    auth = "Token " + token
    profile = get(host, "/1/validate-token", auth)
    require(profile["valid"] is True)
    owner = username(profile["user_name"])
    path = "/1/user/" + quote(owner, safe="") + "/listens?count=50"
    payload = get(host, path, auth)["payload"]
    require(payload.get("user_name", owner) == owner)
    rows = []
    for item in page(payload["listens"]):
        require(item.get("user_name", owner) == owner)
        seconds = number(item["listened_at"], 1)
        track = item["track_metadata"]
        name, artist = string(track["track_name"]), string(track["artist_name"])
        release = string(track["release_name"]) if track.get("release_name") else ""
        recording = item.get("recording_msid") or sha256("\0".join((name, artist, release)).encode()).hexdigest()
        require(isinstance(recording, str) and re.fullmatch(r"[a-zA-Z0-9-]{1,128}", recording))
        parts = ["Release: " + release] if release else []
        rows.append(record(f"{seconds}-{recording}", f"{name} · {artist}",
                           datetime.fromtimestamp(seconds, timezone.utc), *parts))
    return owner, rows


MEDIA = {1: "Book", 2: "Anime", 3: "Music", 4: "Game", 6: "Live action"}
STATES = {1: "Wishlist", 2: "Completed", 3: "In progress", 4: "On hold", 5: "Dropped"}


def collections(token):
    host = "api.bgm.tv"
    auth = "Bearer " + token
    profile = get(host, "/v0/me", auth)
    owner = str(number(profile["id"], 1))
    path = "/v0/users/" + quote(username(profile["username"]), safe="") + "/collections?limit=50&offset=0"
    result = get(host, path, auth)
    rows = []
    for entry in page(result["data"]):
        require(type(entry["private"]) is bool)
        subject = entry.get("subject")
        if entry["private"] or subject is None:
            continue
        identifier = number(entry["subject_id"], 1)
        kind = number(entry["subject_type"], 1)
        require(number(subject["id"]) == identifier and number(subject["type"]) == kind)
        title = string(subject.get("name_cn") or subject["name"])
        rating = number(entry["rate"])
        require(rating <= 10)
        episodes, volumes = number(entry["ep_status"]), number(entry["vol_status"])
        parts = [MEDIA[kind] + " · " + STATES[number(entry["type"], 1)]]
        if rating:
            parts.append(f"My rating: {rating}/10")
        if episodes:
            parts.append(f"Episodes / chapters: {episodes}")
        if volumes:
            parts.append(f"Volumes: {volumes}")
        parts.append(f"https://bgm.tv/subject/{identifier}")
        rows.append(record(str(identifier), title, datetime.fromisoformat(entry["updated_at"]), *parts))
    return owner, rows


def puzzles(token):
    host = "lichess.org"
    auth = "Bearer " + token
    owner = username(get(host, "/api/account", auth)["id"])
    rows = []
    for item in get(host, "/api/puzzle/activity?max=50", auth, lines=True):
        milliseconds = number(item["date"], 10**12)
        require(type(item["win"]) is bool)
        puzzle = item["puzzle"]
        identifier = string(puzzle["id"])
        require(re.fullmatch("[A-Za-z0-9]{1,64}", identifier))
        rating = number(puzzle["rating"])
        themes = puzzle["themes"]
        require(isinstance(themes, list) and len(themes) <= 100)
        result = "Solved" if item["win"] else "Missed"
        parts = [f"{result} · Puzzle rating: {rating}"]
        if themes:
            parts.append("Themes: " + ", ".join(string(theme) for theme in themes))
        parts.append("https://lichess.org/training/" + identifier)
        rows.append(record(f"{milliseconds}-{identifier}", "Lichess puzzle " + identifier,
                           datetime.fromtimestamp(milliseconds // 1000, timezone.utc), *parts))
    return owner, rows


READERS = {"listenbrainz": listens, "bangumi": collections, "lichess": puzzles}


def export(slug: str, folder: Path, token: str) -> int:
    require(isinstance(token, str) and re.fullmatch(r"[A-Za-z0-9._~+/=-]{1,4096}", token))
    owner, rows = READERS[slug](token)
    if not rows:
        return 0
    scope = sha256((slug + "/" + owner).encode()).hexdigest()
    for row in rows:
        row.update(source=slug, account=scope)
    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
    require(token.encode() not in payload)
    return publish.publish(folder / f"{slug}.posfeed", payload)
