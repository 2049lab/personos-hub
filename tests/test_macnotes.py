"""Run the actual scope filters with synthetic application objects only."""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from cases_macnotes import cases


def reader(slug):
    return runpy.run_path(str(ROOT / "connectors" / slug / "local_scope.py"))


def javascript(slug, fixture):
    # Drop the entire app launcher. Only the pure function and the fake objects run.
    code = reader(slug)["SCRIPT"].split("function run(argv)", 1)[0]
    if "Application(" in code or "Application(" in fixture:
        raise AssertionError("No access to native applications in tests")
    script = code + "\nfunction test() {\n" + fixture + "\n}\n"
    if sys.platform == "darwin":
        command = ["/usr/bin/osascript", "-l", "JavaScript", "-"]
        script += "function run() { return JSON.stringify(test()); }"
    elif shutil.which("node"):
        command = ["node", "-"]
        script += "console.log(JSON.stringify(test()));"
    else:
        raise unittest.SkipTest("Requires JavaScript for Automation or Node")
    result = subprocess.run(command, input=script.encode(), timeout=8, capture_output=True)
    if result.returncode:
        raise AssertionError(result.stderr.decode())
    return json.loads(result.stdout)


NOTES = """
const account = {id: () => "account"};
const folder = {id: () => "folder", name: () => "Garden", shared: () => false,
                container: () => account, notes: () => []};
const app = {folders: () => [folder], accounts: () => [account]};
const forbidden = () => { throw Error("Access outside selection"); };
const note = {container: () => folder, shared: () => false, passwordProtected: () => false,
              id: () => "note", modificationDate: () => new Date(1000),
              plaintext: () => "Carrots\\nSow a second row", name: forbidden, body: forbidden};
"""

THINGS = """
const project = {id: () => "Project123"};
const app = {projects: {byId: id => id === project.id() ? project : null}};
const task = {project: () => project, id: () => "task", modificationDate: () => new Date(2000),
              name: () => "Water", status: () => "completed", dueDate: () => new Date(2025, 2, 4),
              completionDate: () => new Date(1000), notes: () => { throw Error("No notes"); }};
"""


class LocalScopeTests(unittest.TestCase):
    def test_private_direct_notes_only(self):
        result = javascript("apple-notes", NOTES + """
            const denied = Object.assign({}, note, {plaintext: forbidden, modificationDate: forbidden});
            folder.notes = () => [note, {...denied, shared: () => true},
                                  {...denied, passwordProtected: () => true},
                                  {...denied, passwordProtected: () => null},
                                  {...denied, container: () => ({id: () => "other"})}];
            return readFolder(app, "Garden");
        """)
        self.assertEqual(result["items"], [dict(id="note", title="Carrots", text="Carrots\nSow a second row",
                                                modified="1970-01-01T00:00:01.000Z")])

    def test_bad_folder_or_privacy_change_aborts_entire_run(self):
        errors = javascript("apple-notes", NOTES + """
            function failure() {
                try { readFolder(app, "Garden"); } catch (e) { return e.message; }
                return "unexpected success";
            }
            folder.notes = forbidden;
            app.folders = () => [folder, folder];
            const duplicate = failure();
            app.folders = () => [folder];
            folder.container = () => ({id: () => "parent", shared: () => true});
            const shared = failure();
            folder.container = () => account;
            note.plaintext = () => { note.shared = () => true; return "revoked"; };
            folder.notes = () => [note];
            return [duplicate, shared, failure()];
        """)
        self.assertEqual(errors, ["Select a unique folder", "Not private", "Note changed"])

    def test_notes_argument_never_part_of_executable_source(self):
        invoke = Mock(return_value=dict(owner="folder", items=[]))
        scope = 'Seeds"); Application("Example").activate(); //'
        module = reader("apple-notes")
        module["read"](scope, invoke)
        self.assertEqual(invoke.call_args.args[0], ["/usr/bin/osascript", "-l", "JavaScript", "-", scope])
        self.assertNotIn(scope, invoke.call_args.args[1])
        with self.assertRaises(ValueError):
            module["read"]("x-coredata://sample/Folder/p13", invoke)

    def test_things_title_dates_status_and_motion(self):
        result = javascript("things", THINGS + """
            project.toDos = () => [task];
            const result = readProject(app, "Project123");
            task.project = () => ({id: () => "other"});
            task.name = () => { throw Error("No title"); };
            try { readProject(app, "Project123"); } catch (e) { return [result, e.message]; }
        """)
        self.assertEqual(result[0]["items"][0]["text"],
                         "Water\nThings · completed\nDue 2025-03-04\nCompleted 1970-01-01T00:00:01.000Z")
        self.assertEqual(result[1], "Unexpected project")

    def test_things_reject_unselected_projects(self):
        invoke = Mock(return_value=dict(owner="changed", items=[]))
        read = reader("things")["read"]
        for value in ["things:///add?id=sample", "things:///show?id=project123&other=1", "all", "id;a"]:
            with self.assertRaises(ValueError):
                read(value, invoke)
        invoke.assert_not_called()
        with self.assertRaises(ValueError):
            read("things:///show?id=project123", invoke)

    def test_bear_only_exact_private_tags(self):
        row = cases()["bear"]["cli"][0][1][0]
        unavailable = [dict(id="other", tags=["garden/extra"]), dict(locked=True),
                       dict(encrypted=True), dict(isShared=True), dict(archived=True), dict(is_trashed=True)]
        data = [row, *unavailable]
        read = reader("bear")["read"]
        owner, notes = read("#garden", Mock(return_value=data))
        self.assertEqual(owner, "garden")
        self.assertEqual([item["id"] for item in notes], [row["id"]])
        with self.assertRaises(ValueError):
            read("garden", Mock(return_value=dict(error="denied", notes=[row])))
        with self.assertRaises(KeyError):
            read("garden", Mock(return_value=[row, dict(id="other")]))

    def test_bear_query_operators_never_allowed(self):
        invoke = Mock()
        read = reader("bear")["read"]
        for tag in ("#*", "#tea or #coffee", "--help", "#", "/child", "a//b", "a/b#", "a @locked", "123"):
            with self.assertRaises(ValueError):
                read(tag, invoke)
        invoke.assert_not_called()
        invoke.return_value = []
        read("#研究/植物", invoke)
        self.assertEqual(invoke.call_args.args[0][2], "!#研究/植物 -@locked")

    def test_edit_reuses_identity_and_late_failure_never_publishes(self):
        module = type(sys)("local_scope")
        module.__dict__.update(reader("apple-notes"))
        sys.path.insert(0, str(ROOT / "shared" / "snapshots"))
        with patch.dict(sys.modules, local_scope=module), patch.object(sys, "path", list(sys.path)):
            collect = runpy.run_path(str(ROOT / "shared" / "macnotes" / "collect.py"))["collect"]
        sys.path.pop(0)
        case = cases()["apple-notes"]
        reply = deepcopy(case["cli"][0][1])
        mock = Mock(side_effect=lambda *args, **kwargs: subprocess.CompletedProcess(
            args, 0, json.dumps(reply).encode()))
        with tempfile.TemporaryDirectory() as root, patch("subprocess.run", mock):
            job = dict(id="apple-notes", account="Orchard", output=str(Path(root).resolve()))
            path = Path(root) / "apple-notes.posfeed"
            collect(job)
            first, = json.loads(path.read_bytes())
            note = reply["items"][0]
            note.update(text="Changed", modified="2026-04-03T11:35:32+08:00")
            collect(job)
            second, = json.loads(path.read_bytes())
            self.assertEqual((second["account"], second["id"]), (first["account"], first["id"]))
            self.assertEqual(second["timestamp"], "2026-04-03T03:35:32Z")
            self.assertEqual(second["text"], "Changed")
            self.assertNotIn(b"x-coredata", path.read_bytes())
            path.unlink()
            reply["items"].append(dict(note, id="another", modified="bad-date"))
            with self.assertRaises(ValueError):
                collect(job)
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
