"""Publish the complete two-week primary calendar window in a single Mac job."""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import google


def collect(job):
    folder = Path(job["output"])
    if job["id"] != "googlecalendar" or not folder.is_absolute() or folder.is_symlink() or not folder.is_dir():
        raise ValueError("Invalid Calendar job.")
    address = google.identity("calendar", google.gws)
    if address != job["account"].casefold():
        raise google.ExportError("Unexpected Google Calendar account.")

    pages = 0

    def events(command, **params):
        nonlocal pages
        page = google.gws(command, **params)
        pages += 1
        if pages == google.MAX_PAGES and page.get("nextPageToken"):
            raise google.ExportError(f"Google Calendar returned more than {google.MAX_PAGES} pages in 14 days.")
        return page

    rows, limited = google.collect("calendar", address, events, google.MAX_ROWS)
    if limited:
        raise google.ExportError(f"Google Calendar has more results after {google.MAX_ROWS:,} events in 14 days.")
    if google.identity("calendar", google.gws) != address:
        raise google.ExportError("Google Calendar account changed.")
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
