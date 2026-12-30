"""Exercise both signed-in paths with synthetic accounts and no network."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "mail")]


def load(folder):
    spec = importlib.util.spec_from_file_location(folder, HERE.parent / folder / "collect.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ms = load("graph")
ws = load("workspace")
STAMP = "2026-05-04T11:22:33.245Z"
ACCOUNT = ("fixture@example.invalid", "demo")
META = dict(id="id", trashed=False, name="Report", modifiedTime=STAMP, version="123")
RUN = {"account": ACCOUNT[0], "resource": "id", "range": "Sheet1!A2:F6"}


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()

    def workspace(self, slug, response, **opts):
        with patch.object(ws.google_extra, "identity", return_value=ACCOUNT), patch.object(ws.google, "gws") as get:
            data = dict(META, mimeType="application/vnd.google-apps." + ws.FORMATS.get(slug, ""))
            get.side_effect = [data, response, data] if slug in ws.FORMATS else [response]
            ws.collect(dict(RUN, id=slug, output=str(self.folder), **opts))
        row, = json.loads((self.folder / (slug + ".posfeed")).read_bytes())
        self.assertEqual(row["source"], slug)
        self.assertNotIn(ACCOUNT[0], str(row))
        return row

    def test_selected_file_text(self):
        run = {"textRun": {"content": "Example"}}
        doc = {"documentId": "id", "body": {"content": [{"paragraph": {"elements": [run]}}]}}
        first = self.workspace("googledocs", doc)
        self.assertEqual(first["text"], "Example")
        run["textRun"]["content"] = "Edited"
        second = self.workspace("googledocs", doc)
        self.assertEqual(first["id"], second["id"])
        self.assertNotEqual(first["text"], second["text"])
        shape = {"shape": {"text": {"textElements": [run]}}}
        slides = {"presentationId": "id", "slides": [{"pageElements": [shape]}]}
        self.assertEqual(self.workspace("googleslides", slides)["text"], "Edited")
        sheet = dict(range="Sheet1!A2:F6", majorDimension="ROWS", values=[["Name", "Count"], ["Story", "2"]])
        self.assertIn("Story\t2", self.workspace("googlesheets", sheet)["text"])
        self.workspace("googlesheets", dict(sheet, range="'Sheet1'!A2:F6"))
        for test in (dict(sheet, range="Other!A2:F6"), dict(sheet, values=[["secret"] * 7]),
                     dict(sheet, values=[["x"]] * 6)):
            with self.assertRaises(ValueError):
                self.workspace("googlesheets", test)
        for area in ("A1", "Sheet1!A1:C600", "Book!B1:A3", "Book!A1:ZZ3"):
            with self.assertRaises(ValueError):
                self.workspace("googlesheets", sheet, range=area)

    def test_scope(self):
        msg = dict(name="spaces/id/messages/x", createTime=STAMP, text="fresh")
        self.assertEqual(self.workspace("googlechat", dict(messages=[msg]))["text"], "fresh")
        with self.assertRaises(ValueError):
            self.workspace("googlechat", dict(messages=[msg]), resource="other")
        meeting = dict(name="conferenceRecords/a", space="spaces/source", startTime=STAMP)
        self.assertIn("spaces/source", self.workspace("googlemeet", dict(conferenceRecords=[meeting]))["text"])
        course = dict(id="a", title="Read", state="PUBLISHED", courseId="id", updateTime=STAMP)
        page = dict(courseWork=[dict(course, state="DRAFT"), course])
        self.assertEqual(self.workspace("googleclassroom", page)["title"], "Read")

    def test_google_account_and_version_changes_fail_closed(self):
        job = dict(RUN, id="googledocs", output=str(self.folder))
        meta = dict(META, mimeType="application/vnd.google-apps.document")
        with patch.object(ws.google_extra, "identity", side_effect=[ACCOUNT, ("other", "demo")]), \
                patch.object(ws.google, "gws", return_value=meta), self.assertRaises(ValueError):
            ws.collect(job)
        data = dict(documentId="id", body={"content":[]})
        with patch.object(ws.google_extra, "identity", return_value=ACCOUNT), \
                patch.object(ws.google, "gws", side_effect=[meta, data, dict(meta, version="456")]), self.assertRaises(ValueError):
            ws.collect(job)
        self.assertFalse(list(self.folder.iterdir()))

    def graph(self, feeds, answers, account="demo"):
        job = dict(feeds=feeds, id="microsoft-365", account=ms.digest(account), output=str(self.folder), token="fake")
        with patch.object(ms.Graph, "get", side_effect=[{"id": "demo"}, *answers]) as get:
            ms.collect(job)
        return [args.args[0] for args in get.call_args_list]

    def test_microsoft_scope_and_identity(self):
        for feeds, account in [("mail", "other"), ("all", "demo"), ("mail,mail", "demo")]:
            with self.assertRaises(ValueError):
                self.graph(feeds, [], account)
        self.assertFalse(list(self.folder.iterdir()))
        row = dict(id="abc", subject="Topic", receivedDateTime=STAMP, body="omitted")
        paths = self.graph("mail", [{"value": [row]}])
        self.assertEqual(len(paths), 2)
        self.assertIn("/inbox/messages", paths[1])
        self.assertNotIn("omitted", (self.folder / "mail.posfeed").read_text())

    def test_microsoft_work_and_calendar(self):
        full = dict(id="a", lastModifiedDateTime=STAMP, title="A", name="F", file={}, displayName="A")
        when = dict(timeZone="UTC", dateTime="2026-05-04T11:22:33.5500000")
        feeds = "calendar,contacts,drive,notes,todo,planner"
        responses = [[dict(id="x", start=when, end=when)], [full], [full, dict(id="folder")], [full],
                     [dict(id="tasks", wellknownListName="defaultList")], [dict(full, status="completed")],
                     [dict(full, createdDateTime=STAMP, percentComplete=50)]]
        self.graph(feeds, [dict(value=rows) for rows in responses])
        rows = [json.loads(p.read_text())[0] for p in self.folder.iterdir()]
        self.assertEqual(len({v["id"] for v in rows}), 6)
        self.assertEqual({v["timestamp"] for v in rows}, {"2026-05-04T11:22:33Z"})

    def test_teams_only_reads_selected_chat(self):
        message = dict(id="one", chatId="19:x@chat", messageType="message", createdDateTime=STAMP,
                       body=dict(contentType="html", content="<b>mint</b>"))
        job = dict(id="microsoft-365", account=ms.digest("fixture"), channel=message["chatId"],
                   feeds="teams", output=str(self.folder), token="fake")
        def responses():
            return patch.object(ms.Graph, "get", side_effect=[dict(id="fixture"), dict(value=[message])])
        with responses() as get:
            ms.collect(job)
        target = get.call_args_list[1].args[0]
        self.assertIn("19%3Ax%40chat/messages", target)
        self.assertNotIn("select", target)
        result = (self.folder / "teams.posfeed").read_text()
        self.assertIn("mint", result)
        self.assertNotIn("<b>", result)
        message["chatId"] = "unexpected"
        with responses(), self.assertRaises(ValueError):
            ms.collect(job)

    def test_graph_rejects_remote_or_cyclic_paging(self):
        for url in ("https://example.invalid/list", "https://graph.microsoft.com/v1.0/me/contacts?$skip=1",
                    "https://graph.microsoft.com/v1.0/me/mailFolders/inbox/messages?$skip=1"):
            with self.assertRaises(ValueError):
                self.graph("mail", [{"value":[], "@odata.nextLink":url}] * 2)
        self.assertFalse(list(self.folder.iterdir()))


if __name__ == "__main__":
    unittest.main()
