"""Exercise packaged code and real hook commands only inside disposable local homes."""
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cases_agenthooks import OTHER, SESSION, cases, event, lines, vscode
from test_worker_contract import stage


class AgentHooks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve() / "Sample's home"
        self.home.mkdir()
        self.env = dict(HOME=str(self.home), PATH=os.defpath, LANG="en_US.UTF-8")
        self.queue = self.home / "Local turns"
        self.queue.mkdir(mode=0o700)
        self.workspace = self.home / "My project"
        self.workspace.mkdir()
        self.worker = self.home / "worker"
        self.worker.mkdir()
        self.calls = 0

    def install_package(self, slug):
        self.slug = slug
        stage(self.worker, slug, cases()[slug])
        self.config = self.home / (".cursor" if slug == "cursor" else ".trae-cn") / "hooks.json"

    def invoke(self, args, data=None, success=True):
        run = subprocess.run(args, input=json.dumps(data).encode(), capture_output=True,
                             env=self.env, cwd=self.workspace, timeout=10)
        self.assertEqual(run.returncode, 0 if success else 1, run.stderr[:180])
        self.assertNotIn(b"not-for-sharing", run.stdout + run.stderr)
        return run.stdout

    def setup_hook(self, action="install", success=True, folder=None):
        self.invoke([sys.executable, "-ISB", self.worker / "setup_hook.py", action, self.slug,
                     folder or self.queue, "--project", self.workspace], success=success)

    def collect(self, success=True):
        self.calls += 1
        output = self.home / f"result-{self.calls}"
        output.mkdir()
        job = dict(id=self.slug, account="local", input=str(self.queue), output=str(output))
        self.invoke([sys.executable, "-ISB", self.worker / "collect.py"], job, success=success)
        if not success:
            self.assertFalse(list(output.iterdir()))
        rows = []
        for path in output.glob("*.posfeed"):
            self.assertNotIn(b"not-for-sharing", path.read_bytes())
            rows.extend(json.loads(path.read_bytes()))
        return rows

    def check_registration(self, slug):
        self.install_package(slug)
        self.config.parent.mkdir()
        original = {"version": 1, "hooks": {"SessionStart": [{"command": "existing-tool"}]}}
        self.config.write_text(json.dumps(original))
        self.setup_hook()
        configured = self.config.read_bytes()
        self.setup_hook()
        self.assertEqual(self.config.read_bytes(), configured)
        other = self.home / "Other"
        other.mkdir()
        self.setup_hook(folder=other, success=False)
        self.assertEqual(self.config.read_bytes(), configured)
        events = json.loads(configured)["hooks"]
        if slug == "cursor":
            start, end = "beforeSubmitPrompt", "afterAgentResponse"
            identity = dict(conversation_id="session-one", generation_id="turn-one")
            answer = dict(text="Spring planting")
        else:
            start, end = "UserPromptSubmit", "Stop"
            identity = dict(session_id="session-one")
            answer = dict(last_assistant_message="Spring planting")

        def run(name, roots=None, **payload):
            [entry] = events[name]
            command = entry["command"] if slug == "cursor" else entry["hooks"][0]["command"]
            data = dict(identity, hook_event_name=name, workspace_roots=roots or [str(self.workspace)],
                        attachments=["not-for-sharing"], reasoning="not-for-sharing", **payload)
            self.assertEqual(json.loads(self.invoke(shlex.split(command), data)), {"continue": True})

        self.assertFalse(self.collect())
        run(start, [str(other)], prompt="not-for-sharing")
        run(end, **answer)
        run(start, prompt="When should I plant peas?")
        self.assertFalse(self.collect())
        run(end, **answer)
        run(end, **answer)
        rows = self.collect()
        self.assertEqual(rows, self.collect())
        self.assertEqual(len(rows), 1)
        self.assertIn("Spring planting", rows[0]["text"])
        self.assertIn("When should I plant peas?", rows[0]["text"])
        for path in self.queue.rglob("*"):
            if path.is_file():
                self.assertNotIn(b"not-for-sharing", path.read_bytes())
                self.assertEqual(path.stat().st_mode & 0o077, 0)
        if slug == "cursor":
            identity["generation_id"] = "turn-two"
        run(start, prompt="When to water?")
        run(end, **answer)
        self.assertEqual(len(self.collect()), 2)
        run(start, prompt="No completion")
        self.setup_hook("uninstall")
        self.setup_hook("uninstall")
        self.assertFalse(list(self.queue.rglob("*.pending")))
        self.assertEqual(json.loads(self.config.read_bytes()), original)
        self.collect(success=False)
        self.setup_hook()
        self.assertEqual(len(self.collect()), 2)
        self.setup_hook("uninstall")

    def test_cursor_hook(self):
        self.check_registration("cursor")

    def test_trae_hook(self):
        self.check_registration("trae")

    def test_conflicting_config_is_untouched(self):
        self.install_package("cursor")
        self.config.parent.mkdir()
        for data in (b'{invalid', b'{"hooks":{},"hooks":{}}', b'{"version":2}', b'{"hooks":"invalid"}'):
            self.config.write_bytes(data)
            self.setup_hook(success=False)
            self.assertEqual(self.config.read_bytes(), data)
        self.config.unlink()
        target = self.home / "outside"
        target.write_bytes(b'{}')
        self.config.symlink_to(target)
        self.setup_hook(success=False)
        self.assertEqual(target.read_bytes(), b'{}')

    def test_managed_receiver_survives_worker_exit_and_stops_on_configuration_conflict(self):
        self.install_package("cursor")
        self.invoke([sys.executable, "-ISB", self.worker / "setup_hook.py", "install", "cursor", self.queue])
        previous = self.config.read_bytes()
        hooks = json.loads(previous)["hooks"]
        self.worker.rename(self.home / "unloaded")
        fields = dict(conversation_id="sample", generation_id="one")
        for name, text in (("beforeSubmitPrompt", dict(prompt="A new garden?")),
                           ("afterAgentResponse", dict(text="Try a box."))):
            command = shlex.split(hooks[name][0]["command"])
            self.invoke(command, dict(fields, hook_event_name=name, **text))
        (self.home / "unloaded").rename(self.worker)
        self.assertEqual(len(self.collect()), 1)
        self.config.write_bytes(b"{broken")
        self.setup_hook("uninstall", success=False)
        self.assertEqual(self.config.read_bytes(), b"{broken")
        prompt = shlex.split(hooks["beforeSubmitPrompt"][0]["command"])
        self.invoke(prompt, dict(fields, hook_event_name="beforeSubmitPrompt", prompt="not-for-sharing"))
        self.assertFalse(list(self.queue.rglob("*.pending")))
        self.config.write_bytes(previous)
        self.setup_hook("uninstall")
        self.assertEqual(json.loads(self.config.read_bytes())["hooks"], {})

    def test_inputs_do_not_follow_links(self):
        self.install_package("copilot")
        link = self.queue / SESSION
        link.symlink_to(self.workspace)
        self.collect(success=False)
        link.unlink()
        link.mkdir()
        secret = self.home / "outside"
        secret.write_bytes(b'not-for-sharing')
        (link / "events.jsonl").symlink_to(secret)
        self.collect(success=False)
        (link / "events.jsonl").unlink()
        os.link(secret, link / "events.jsonl")
        self.collect(success=False)

    def test_copilot_vscode_filters_and_journal_edits(self):
        self.install_package("copilot")
        original = vscode()
        request = original["requests"][0]
        request["response"].extend([dict(value="old"), dict(value="not-for-sharing", subAgentInvocationId="x")])
        path = self.queue / f"{OTHER}.json"
        path.write_text(json.dumps(original))
        rows = self.collect()
        self.assertEqual(len(rows), 1)
        path.unlink()
        revised = self.queue / f"{OTHER}.jsonl"
        revised.write_bytes(lines(dict(kind=0, v=original),
                                  dict(kind=1, k=["requests", 0, "isHidden"], v=True),
                                  dict(kind=3, k=["requests", 0, "isHidden"]),
                                  dict(kind=2, k=["requests", 0, "response"], i=2, v=[dict(value="new")])))
        [after] = self.collect()
        self.assertEqual(rows[0]["id"], after["id"])
        self.assertIn("new", after["text"])
        self.assertNotIn("old", after["text"])
        request["agent"]["extensionId"] = "other.provider"
        revised.write_bytes(lines(dict(kind=0, v=original)))
        self.assertFalse(self.collect())

    def test_copilot_replay_appended_turn_and_partial_file(self):
        self.install_package("copilot")
        fixture = cases()["copilot"]["directory"]
        for relative, data in fixture.items():
            path = self.queue / relative
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(data)
        rows = self.collect()
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows, self.collect())
        path = self.queue / SESSION / "events.jsonl"
        with path.open("ab") as file:
            file.write(lines(event("user.message", "s", content="not-for-sharing", source="skill-loader"),
                             event("assistant.message", "t", content="not-for-sharing"),
                             event("user.message", "q2", content="What time?"),
                             event("assistant.message", "sub", agentId="child", content="not-for-sharing"),
                             event("assistant.message", "a2", content="Every morning")))
        expanded = self.collect()
        self.assertEqual(len(expanded), 3)
        self.assertTrue(all(row in expanded for row in rows))
        with path.open("ab") as file:
            file.write(b'{"partial":"not-for-sharing"')
        self.collect(success=False)


if __name__ == "__main__":
    unittest.main()
