"""Publish an explicitly chosen media, bookmark or activity export. See history.md."""
from __future__ import annotations

import argparse
import csv
from datetime import UTC, datetime
from html.parser import HTMLParser
from io import StringIO
import json
from pathlib import Path
import plistlib
import re
import sys
from urllib.parse import parse_qs, urlsplit
from xml.parsers.expat import ExpatError

sys.path.insert(0, str(Path(__file__).resolve().parent))
import local
import publish


def iso(value):
    when = datetime.fromisoformat(value)
    if when.tzinfo is None:
        raise local.ExportError("Missing timestamp offset in history.")
    return when.astimezone(UTC)


def spotify(data):
    for play in local.array(data):
        duration = play["ms_played"]
        if type(duration) is not int or duration < 0:
            raise local.ExportError("Invalid playback duration.")
        if play.get("incognito_mode") or not duration:
            continue
        track = play.get("master_metadata_track_name")
        episode = play.get("episode_name")
        if track:
            title, creator = track, play.get("master_metadata_album_artist_name")
            uri = play.get("spotify_track_uri")
        elif episode:
            title, creator = episode, play.get("episode_show_name")
            uri = play.get("spotify_episode_uri")
        else:
            continue
        when = iso(play["ts"])
        label = local.label(creator, "Spotify")
        identity = uri or [label, title]
        yield local.message(when.isoformat(), json.dumps(identity), when, title, label,
                            f"{title} · {duration / 1000:g} s")


def video_id(url):
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https") or parsed.username is not None:
        return None
    if parsed.hostname == "youtu.be":
        video = parsed.path.strip("/")
    elif parsed.hostname in {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}:
        if parsed.path == "/watch":
            video = parse_qs(parsed.query, max_num_fields=100).get("v", [""])[0]
        elif parsed.path.startswith("/shorts/"):
            video = parsed.path[8:].strip("/")
        else:
            return None
    else:
        return None
    return video if re.fullmatch(r"[a-zA-Z0-9_-]{11}", video) else None


def youtube(data):
    for event in local.array(data):
        video = video_id(event.get("titleUrl") or "")
        if not video or any(d.get("name") == "From Google Ads" for d in event.get("details", [])):
            continue
        when = iso(event["time"])
        author = next((v["name"] for v in event.get("subtitles", []) if v.get("name")), "YouTube")
        yield local.message(when.isoformat(), video, when, event["title"], author,
                            "https://www.youtube.com/watch?v=" + video)


def bookmark(url, title, when, key=None):
    # Never follow URLs or preserve embedded credentials, query parameters or fragments.
    parts = urlsplit(url)
    if (parts.scheme not in ("http", "https") or not parts.hostname or parts.username is not None
            or "\\" in parts.netloc or any(c.isspace() for c in parts.netloc)):
        return None
    link = parts._replace(query="", fragment="").geturl()
    if not title or title.lstrip().lower().startswith(("http://", "https://")):
        title = parts.hostname
    return local.message("bookmark", key or json.dumps([url, when.isoformat()]), when, title, "URL", link)


class BookmarkHTML(HTMLParser):
    """Chrome's exported HTML includes ordinary text and optional inlined icon data."""

    def __init__(self):
        super().__init__()
        self.anchor = None
        self.titles = []
        self.rows = []

    def handle_starttag(self, tag, attrs):
        if tag != "a":
            return
        if self.anchor is not None:
            raise local.ExportError("Incomplete bookmark HTML.")
        self.anchor = dict(attrs)
        self.titles = []

    def handle_data(self, data):
        if self.anchor is not None:
            self.titles.append(data)

    def handle_endtag(self, tag):
        if tag != "a" or self.anchor is None:
            return
        attrs, self.anchor = self.anchor, None
        stamp = int(attrs.get("add_date") or 0)
        if stamp > 0 and attrs.get("href"):
            entry = bookmark(attrs["href"], "".join(self.titles), local.epoch(stamp))
            if entry:
                self.rows.append(entry)


def chrome(text):
    if not re.match(r"\s*<!DOCTYPE\s+NETSCAPE-Bookmark-file-1\s*>", text, re.I):
        raise local.ExportError("Choose an exported Chrome bookmarks HTML file.")
    parser = BookmarkHTML()
    parser.feed(text)
    parser.close()
    if parser.anchor is not None:
        raise local.ExportError("Incomplete bookmark HTML.")
    return parser.rows


def safari(raw):
    nodes = [plistlib.loads(raw)]
    visited = set()
    while nodes:
        item = nodes.pop()
        if id(item) in visited:
            raise local.ExportError("Invalid reading list tree.")
        visited.add(id(item))
        if "Children" in item:
            nodes.extend(reversed(local.array(item["Children"])))
        reading = item.get("ReadingList")
        if not reading or "DateAdded" not in reading:
            continue
        added = reading["DateAdded"]
        # Python 3.11 plistlib decodes plist dates as naive UTC.
        when = added.replace(tzinfo=UTC) if isinstance(added, datetime) else iso(added)
        title = item.get("URIDictionary", {}).get("title") or item.get("Title")
        row = bookmark(item["URLString"], title, when, item.get("WebBookmarkUUID"))
        if row:
            yield row


def activity_time(value):
    # The English CSV omits the UTC offset. Prefer explicit offsets when present.
    value = " ".join(value.split())
    try:
        when = datetime.fromisoformat(value)
    except ValueError:
        for pattern in ("%b %d, %Y, %I:%M:%S %p", "%b %d, %Y, %H:%M:%S",
                        "%d %b %Y, %H:%M:%S", "%b %d, %Y %I:%M:%S %p"):
            try:
                return datetime.strptime(value, pattern).replace(tzinfo=UTC)
            except ValueError:
                continue
        raise local.ExportError("Unsupported activity date. Choose an English Strava export.") from None
    return when if when.tzinfo else when.replace(tzinfo=UTC)


def strava(text):
    reader = csv.reader(StringIO(text, newline=""), strict=True)
    fields = next(reader, [])
    # Raw exports repeat Elapsed Time and Distance with different presentations.
    names = ["Activity ID", "Activity Date", "Activity Name", "Activity Type"]
    if any(fields.count(name) != 1 for name in names):
        raise local.ExportError("Choose an English Strava activities.csv export.")
    indexes = [fields.index(name) for name in names]
    duration = fields.index("Elapsed Time") if "Elapsed Time" in fields else None
    for row in reader:
        if not row:
            continue
        if len(row) != len(fields):
            raise local.ExportError("Incomplete Strava CSV row.")
        identifier, date, title, sport = [row[i].strip() for i in indexes]
        if not identifier.isdecimal() or not sport:
            raise local.ExportError("Missing Strava activity ID or sport.")
        parts = [sport]
        if duration is not None and row[duration]:
            seconds = row[duration].strip()
            if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", seconds):
                raise local.ExportError("Unexpected Strava duration.")
            parts.append(seconds + " s")
        yield local.message("activity", identifier, activity_time(date), title or sport,
                            "Strava", " · ".join(parts))


READERS = {"spotify": spotify, "youtube": youtube, "chrome": chrome, "safari": safari, "strava": strava}


def collect(source, path, account):
    data = local.read_export(Path(path), binary=source == "safari")
    if source in ("spotify", "youtube"):
        data = json.loads(data, object_pairs_hook=publish.unique_fields)
    return local.snapshot(source, account, READERS[source](data))


def export(source, path, output, account):
    return local.publish_snapshot(output, lambda: collect(source, path, account))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=READERS)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--account", required=True, help="Stable, opaque account label")
    args = parser.parse_args()
    try:
        count, files = export(args.source, args.input, args.output, args.account)
    except (local.ExportError, publish.FeedError) as exc:
        sys.exit(str(exc))
    except OSError:
        sys.exit("Cannot access export or destination. Check permissions, paths and links.")
    except (ValueError, TypeError, LookupError, AttributeError, OverflowError, RecursionError,
            ExpatError, plistlib.InvalidFileException, csv.Error):
        sys.exit("Invalid export or timestamp. Check the selected source and file format.")
    print(f"Published {count} records in {files} file(s).")


if __name__ == "__main__":
    main()
