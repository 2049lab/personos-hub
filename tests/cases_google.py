"""Minimal synthetic gws replies for the eleven packages that use the CLI."""
from datetime import datetime, timedelta, timezone


def cases():
    address = "garden@example.invalid"
    job = dict(account=address)
    stamp = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(timespec="seconds")
    drive = ("drive about get", dict(user=dict(emailAddress=address, permissionId="owner")))
    people = ("people people get", dict(resourceName="people/owner", emailAddresses=[
        dict(value=address, metadata=dict(primary=True, verified=True))]))
    gmail = ("gmail users getProfile", dict(emailAddress=address))
    calendar = ("calendar calendarList get", dict(id=address, primary=True))

    def checked(identity, *steps, expected, **extra):
        calls = [identity]
        for step in steps:
            calls.extend([step, identity])
        return dict(job=dict(job, **extra), cli=calls, expected=expected)

    result = {
        "gmail": dict(job=job, expected="Watering day", cli=[
            gmail, gmail, ("gmail users messages list", dict(messages=[dict(id="mail")])),
            ("gmail users messages get", dict(id="mail", internalDate="1775001000000", labelIds=["INBOX"],
                                              payload=dict(headers=[dict(name="Subject", value="Watering day")]))),
            gmail]),
        "googlecalendar": dict(job=job, expected=["Inspect trays", "Repot lilies"], cli=[
            calendar,
            ("calendar events list", dict(nextPageToken="more", items=[
                dict(id=str(i), summary="Inspect trays", start=dict(dateTime=stamp), status="confirmed")
                for i in range(50)])),
            ("calendar events list", dict(items=[
                dict(id="50", summary="Repot lilies", start=dict(dateTime=stamp), status="confirmed")])), calendar]),
        "googledrive": checked(drive, ("drive files list", dict(files=[
            dict(id="file", name="Watering chart", modifiedTime=stamp, mimeType="text/plain", trashed=False)])),
            expected="Watering chart"),
        "googletasks": checked(people, ("tasks tasklists list", dict(items=[dict(id="list", title="Garden")])),
            ("tasks tasks list", dict(items=[dict(id="1", title="Label peas", updated=stamp, status="needsAction")])),
            expected="Label peas"),
        "googlecontacts": checked(people, ("people people connections list", dict(connections=[
            dict(metadata=dict(sources=[dict(type="CONTACT", id="1", updateTime=stamp)]),
                 names=[dict(displayName="Rose Green", metadata=dict(primary=True))])])),
            expected="Rose Green"),
        "googlechat": checked(drive, ("chat spaces messages list", dict(messages=[
            dict(name="spaces/abc/messages/m1", text="Plant poppies", createTime=stamp)])),
            resource="abc", expected="Plant poppies"),
        "googleclassroom": checked(drive, ("classroom courses courseWork list", dict(courseWork=[
            dict(courseId="123", state="PUBLISHED", id="2", updateTime=stamp, title="Classify ferns")])),
            resource="123", expected="Classify ferns"),
        "googlemeet": checked(drive, ("meet conferenceRecords list", dict(conferenceRecords=[
            dict(name="conferenceRecords/1", space="spaces/botany", startTime=stamp)])), expected="spaces/botany"),
    }
    span = dict(textRun=dict(content="Garden project"))
    for slug, kind, command, response in [
        ("googledocs", "document", "docs documents get",
         dict(documentId="doc", body=dict(content=[dict(paragraph=dict(elements=[span]))]))),
        ("googlesheets", "spreadsheet", "sheets spreadsheets values get",
         dict(range="Sheet1!A1:B2", majorDimension="ROWS", values=[["Garden project"]])),
        ("googleslides", "presentation", "slides presentations get",
         dict(presentationId="doc", slides=[dict(pageElements=[dict(shape=dict(text=dict(textElements=[span])))])])),
    ]:
        meta = ("drive files get", dict(id="doc", name="Planting", modifiedTime=stamp, version="2",
                                       mimeType="application/vnd.google-apps." + kind, trashed=False))
        extra = {"range": response["range"]} if "range" in response else {}
        result[slug] = checked(drive, meta, (command, response), meta,
                               expected="Garden project", resource="doc", **extra)
    return result
