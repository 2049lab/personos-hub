"""Read a single selected Google Workspace resource, or the signed-in user's Meet history."""
from __future__ import annotations

from datetime import datetime
import json
import os
from pathlib import Path
import re
import sys
import unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parent))
import google
import google_extra
import publish

FORMATS = {"googledocs": "document", "googlesheets": "spreadsheet", "googleslides": "presentation"}


def require(ok):
    if not ok:
        raise ValueError("Unexpected or incomplete Google resource.")


def resource(request):
    value = request["resource"]
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,256}", value))
    return value


def read(profile, command, **params):
    data = google.gws(command, **params)
    require(google_extra.identity("googledrive") == profile)
    return data


def extract(slug, target, request, profile):
    if slug == "googledocs":
        doc = read(profile, "docs documents get", documentId=target, includeTabsContent=False,
                   fields="documentId,body(content(paragraph(elements(textRun(content)))))")
        require(doc["documentId"] == target)
        return "".join(span.get("textRun", {}).get("content", "")
                       for block in doc["body"]["content"] for span in block.get("paragraph", {}).get("elements", []))
    if slug == "googleslides":
        slides = read(profile, "slides presentations get", presentationId=target,
                      fields="presentationId,slides(pageElements(shape(text(textElements(textRun(content))))))")
        require(slides["presentationId"] == target)
        return "\n".join("".join(span.get("textRun", {}).get("content", "")
                                 for shape in page.get("pageElements", [])
                                 for span in shape.get("shape", {}).get("text", {}).get("textElements", []))
                         for page in slides.get("slides", []))
    area = request["range"].strip()
    cells = re.fullmatch(r"[^!\r\n]{1,100}!([A-Za-z]{1,2})([1-9][0-9]{0,6}):([A-Za-z]{1,2})([1-9][0-9]{0,6})", area)
    require(cells and not any(c in area for c in "?#%/\\") and 0 <= int(cells[4]) - int(cells[2]) < 500)
    def column(s):
        return sum((ord(c) - 64) * 26 ** n for n, c in enumerate(reversed(s.upper())))
    require(0 <= column(cells[3]) - column(cells[1]) < 30)
    data = read(profile, "sheets spreadsheets values get", spreadsheetId=target, range=area,
                majorDimension="ROWS", valueRenderOption="FORMATTED_VALUE")
    def normalized(value):
        sheet, bounds = value.rsplit("!", 1)
        if sheet.startswith("'") and sheet.endswith("'"):
            sheet = sheet[1:-1].replace("''", "'")
        return sheet.casefold(), bounds.upper()
    require(data.get("majorDimension") == "ROWS" and normalized(data["range"]) == normalized(area))
    rows = data.get("values", [])
    width = column(cells[3]) - column(cells[1]) + 1
    height = int(cells[4]) - int(cells[2]) + 1
    require(isinstance(rows, list) and len(rows) <= height)
    require(all(isinstance(row, list) and len(row) <= width for row in rows))
    return "\n".join("\t".join("" if cell is None else str(cell) for cell in row) for row in rows)


def records(request, profile):
    slug = request["id"]
    if slug in FORMATS:
        target = resource(request)
        def metadata():
            return read(profile, "drive files get", fileId=target, supportsAllDrives=True,
                        fields="id,name,modifiedTime,version,trashed,mimeType")
        item = metadata()
        require(item["id"] == target and item["trashed"] is False
                and item["mimeType"] == "application/vnd.google-apps." + FORMATS[slug])
        content = extract(slug, target, request, profile)
        require(metadata() == item)
        # A range label alone must never replace a previously collected value.
        if not any(c.isprintable() and not c.isspace() for c in content):
            return
        key = target
        if slug == "googlesheets":
            area = request["range"].strip()
            key += "/" + area
            content = area + "\n" + content
        yield key, item["name"], item["modifiedTime"], content.strip()
    elif slug == "googlemeet":
        page = read(profile, "meet conferenceRecords list", pageSize=50,
                    fields="conferenceRecords(name,space,startTime,endTime),nextPageToken")
        for item in page.get("conferenceRecords", []):
            require(item["name"].startswith("conferenceRecords/"))
            yield item["name"], "Google Meet", item["startTime"], item["space"] + "\n" + item.get("endTime", "In progress")
    elif slug == "googleclassroom":
        course = resource(request)
        page = read(profile, "classroom courses courseWork list", courseId=course, pageSize=50,
                    orderBy="updateTime desc", fields="courseWork(id,courseId,title,state,description,updateTime),nextPageToken")
        for item in page.get("courseWork", []):
            require(item["courseId"] == course)
            if item["state"] == "PUBLISHED":
                yield course + "/" + item["id"], item["title"], item["updateTime"], item.get("description") or item["title"]
    elif slug == "googlechat":
        space = "spaces/" + resource(request)
        page = read(profile, "chat spaces messages list", parent=space, pageSize=50, orderBy="createTime DESC",
                    fields="messages(name,text,createTime,sender(displayName)),nextPageToken")
        for item in page.get("messages", []):
            require(item["name"].startswith(space + "/messages/"))
            if item.get("text", "").strip():
                yield item["name"], item.get("sender", {}).get("displayName") or "Google Chat", item["createTime"], item["text"]
    else:
        raise ValueError("Unsupported service.")


def collect(request):
    profile = google_extra.identity("googledrive")
    require(profile[0] == google_extra.address(request["account"]))
    slug = request["id"]
    rows = []
    for key, title, stamp, content in records(request, profile):
        title = "".join(c for c in title if unicodedata.category(c) not in ("Cc", "Cf")).strip()
        stamp = datetime.fromisoformat(stamp)
        require(stamp.tzinfo is not None)
        rows.append(dict(source=slug, account=google.digest("workspace/" + profile[1]), id=google.digest(key),
                         title=title.encode()[:512].decode(errors="ignore") or slug,
                         timestamp=google.timestamp(stamp), text=content))
    if rows:
        publish.publish(Path(request["output"]) / (slug + ".posfeed"), json.dumps(rows, ensure_ascii=False).encode())


if __name__ == "__main__":
    os.umask(0o077)
    try:
        collect(json.load(sys.stdin))
    except Exception:
        sys.exit("Unable to read the selected Google resource.")
