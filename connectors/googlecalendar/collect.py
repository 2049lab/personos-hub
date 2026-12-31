"""Publish the complete two-week primary calendar window in a single Mac job."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import google


def instant(field):
    value = datetime.fromisoformat(field["dateTime"])
    if value.tzinfo is None:
        value = value.replace(tzinfo=ZoneInfo(field["timeZone"]))
    return value


def interval(item):
    start = item["start"]
    end = None if item.get("endTimeUnspecified") else item.get("end")
    if "date" in start:
        if not end:
            return None
        # Calendar gives the first day outside the event, even across a daylight-saving change.
        first = date.fromisoformat(start["date"])
        last = date.fromisoformat(end["date"]) - timedelta(days=1)
        if last < first:
            raise google.ExportError("Invalid all-day Calendar interval.")
        return f"All day {first} – {last}" if last > first else None

    first = instant(start)
    # The shared reader expects an explicit UTC offset when producing the timeline timestamp.
    start["dateTime"] = first.isoformat()
    if not end:
        return None
    last = instant(end)
    if last.astimezone(timezone.utc) < first.astimezone(timezone.utc):
        raise google.ExportError("Invalid Calendar interval.")
    return first.isoformat(timespec="seconds") + " – " + last.isoformat(timespec="seconds")


def collect(job):
    folder = Path(job["output"])
    if job["id"] != "googlecalendar" or not folder.is_absolute() or folder.is_symlink() or not folder.is_dir():
        raise ValueError("Invalid Calendar job.")
    address = google.identity("calendar", google.gws)
    if address != job["account"].casefold():
        raise google.ExportError("Unexpected Google Calendar account.")

    pages = 0
    intervals = {}

    def events(command, **params):
        nonlocal pages
        params["fields"] = ("timeZone,nextPageToken,items(id,status,summary,start(date,dateTime,timeZone),"
                            "end(date,dateTime,timeZone),endTimeUnspecified)")
        page = google.gws(command, **params)
        for item in page.get("items", []):
            if item["status"] != "cancelled" and (detail := interval(item)):
                intervals[google.digest(item["id"])] = detail
        pages += 1
        if pages == google.MAX_PAGES and page.get("nextPageToken"):
            raise google.ExportError(f"Google Calendar returned more than {google.MAX_PAGES} pages in 14 days.")
        return page

    rows, limited = google.collect("calendar", address, events, google.MAX_ROWS)
    if limited:
        raise google.ExportError(f"Google Calendar has more results after {google.MAX_ROWS:,} events in 14 days.")
    if google.identity("calendar", google.gws) != address:
        raise google.ExportError("Google Calendar account changed.")
    for row in rows:
        row["text"] = intervals.get(row["id"], row["text"])
    if rows:
        google.replace(folder / "calendar.posfeed", rows)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        collect(json.load(sys.stdin))
    except google.ExportError as error:
        sys.exit(str(error))
    except Exception:
        sys.exit("The Google Calendar sync did not complete.")
