"""Build and run local ZIPs with synthetic inputs, a fake OAuth reply and host-owned mail progress."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "scripts/customize.py"
WORKER = b'''import json
import hashlib
from pathlib import Path
import sys
import mail_cursor
payload = sys.stdin.buffer.read()
job = json.loads(payload)
out = Path(job["output"])
records = json.loads(Path(job["input"]).read_bytes())
progress = mail_cursor.load(out, "account") or {"page": 0}
print('{"refreshToken":"replacement"}', flush=True)
(out / ".run").write_text(hashlib.sha256(payload).hexdigest())
for index, record in enumerate(records):
    (out / f"{index}.posfeed").write_text(json.dumps(record))
mail_cursor.save(out, "account", {"page": progress["page"] + 1}, more=True)
if job.get("fail"):
    sys.exit("Synthetic upstream error")
sys.exit(0)
'''
KEEP = "def transform(record):\n    return record\n"


class LocalPolicy(unittest.TestCase):
    def setUp(self):
        self.work = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.hub = self.work / "hub"
        self.source = self.hub / "connectors/demo"
        self.source.mkdir(parents=True)
        self.policy = self.work / "record_policy.py"
        self.output = self.work / "packages"
        self.input = self.work / "input.json"
        self.rows = [dict(source="gmail", account="account", id=str(i), timestamp="2026-04-02T09:00:00Z",
                          title=title, text="From: River") for i, title in enumerate(["Garden plans", "Coupon"])]
        self.input.write_text(json.dumps(self.rows))
        files = {"connectors/demo/collect.py": WORKER, "connectors/demo/cli_account.py": b"",
                 "shared/mail/mail_cursor.py": (ROOT / "shared/mail/mail_cursor.py").read_bytes()}
        for name, data in files.items():
            path = self.hub / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        self.manifest = dict(format=1, id="demo", name="Garden", version="0.3.5", kind="collector",
                             collection=["scheduled"], platforms=["macos"], capabilities=["sync"],
                             permissions=["local-client", "network"], sources=["gmail"],
                             runtime=dict(type="python-worker-v1",
                                          files={n: hashlib.sha256(d).hexdigest() for n, d in files.items()}))
        self.path = self.source / "connector.json"
        self.path.write_text(json.dumps(self.manifest))

    def build(self, policy=KEEP, *args, ok=True):
        self.policy.write_text(policy)
        result = subprocess.run([sys.executable, "-IB", TOOL, "demo", "--policy", self.policy,
                                 "--root", self.hub, "--output", self.output, *args],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        if ok:
            return Path(result.stdout.strip())
        return result.stderr

    def run_zip(self, archive, previous=None, *, fail=False, ok=True):
        work = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        with ZipFile(archive) as bundle:
            row = json.loads(bundle.read("connector.json"))
            files = row["runtime"]["files"]
            self.assertCountEqual(bundle.namelist(), ["connector.json", *files])
            for relative, digest in files.items():
                data = bundle.read(relative)
                self.assertEqual(hashlib.sha256(data).hexdigest(), digest)
                (work / Path(relative).name).write_bytes(data)
        folder = work / "out"
        folder.mkdir()
        state = folder / ".mail-state.json"
        if previous:
            state.write_bytes(previous)
        payload = json.dumps(dict(id="demo", input=str(self.input), output=str(folder), fail=fail), indent=2).encode()
        result = subprocess.run([sys.executable, "-IB", work / "collect.py"], input=payload, cwd=folder,
                                env={"HOME": str(work), "PATH": "", "PERSONOS_MAIL_CURSOR": "1"},
                                capture_output=True, timeout=10)
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        self.assertEqual(result.stdout, b'{"refreshToken":"replacement"}\n')
        self.assertNotIn(b"River", result.stderr)
        self.assertEqual((folder / ".run").read_text(), hashlib.sha256(payload).hexdigest())
        self.assertEqual(state.read_bytes() if state.exists() else None, previous)
        feeds = sorted(folder.glob("*.posfeed"))
        proposal = folder / ".mail-next.json"
        if ok:
            return [r for f in feeds for r in json.loads(f.read_bytes())], proposal.read_bytes()
        self.assertEqual(feeds, [])
        self.assertFalse(proposal.exists())

    def test_custom_zip_replay_and_progress(self):
        original = {p: p.read_bytes() for p in self.hub.rglob("*") if p.is_file()}
        archive = self.build('''def transform(record):
    print(record["text"])
    if record["title"] == "Coupon":
        return None
    record["text"] = record["title"]
    return record
''')
        self.assertEqual(archive.name, "demo-0.3.6.zip")
        with ZipFile(archive) as bundle:
            row = json.loads(bundle.read("connector.json"))
            self.assertEqual(row["permissions"], self.manifest["permissions"])
            self.assertTrue({"connectors/demo/collect.py", "connectors/demo/cli_account.py",
                             "shared/mail/mail_cursor.py"} <= row["runtime"]["files"].keys())
            self.assertEqual(bundle.read("connectors/demo/base_collect.py"), WORKER)
        rows, proposal = self.run_zip(archive)
        self.assertEqual(rows, [dict(self.rows[0], text="Garden plans")])
        self.assertEqual(self.run_zip(archive), (rows, proposal))
        self.assertEqual(json.loads(self.run_zip(archive, proposal)[1])["state"], {"page": 2})
        self.assertEqual(json.loads(self.input.read_bytes()), self.rows)
        self.assertEqual(original, {p: p.read_bytes() for p in self.hub.rglob("*") if p.is_file()})

    def test_filter_everything_and_rollback_after_failure(self):
        empty, proposal = self.run_zip(self.build("def transform(record):\n    return None"))
        self.assertEqual(empty, [])
        self.assertTrue(json.loads(proposal)["more"])
        self.assertEqual(json.loads(proposal)["state"], {"page": 1})
        self.run_zip(self.build(KEEP, "--version", "0.4.0"), proposal, fail=True, ok=False)
        for index, change in enumerate([
            'raise ValueError(record["text"])', 'raise SystemExit(0)', 'record["title"] = ""',
            'record["text"] = "x" * 530000', 'record["extra"] = "unexpected"',
            *[f'record["{k}"] = "changed"' for k in ("id", "account", "source", "timestamp")],
        ]):
            with self.subTest(change=change):
                source = f'def transform(record):\n    if record["id"] == "1":\n        {change}\n    return record'
                self.run_zip(self.build(source, "--version", f"0.5.{index}"), proposal, ok=False)

    def test_static_packaging_and_version_guards(self):
        marker = self.work / "executed"
        source = f'from pathlib import Path\nPath({str(marker)!r}).touch()\n' + KEEP
        archive = self.build(source)
        before = archive.read_bytes()
        self.assertFalse(marker.exists())
        self.assertEqual(self.build(source).read_bytes(), before)
        self.assertIn("different bytes", self.build(KEEP, ok=False))
        self.assertEqual(archive.read_bytes(), before)
        self.assertIn("higher", self.build(KEEP, "--version", "0.3.5", ok=False))
        self.assertIn("transform", self.build("def other(): pass", ok=False))
        self.assertIn("Invalid Python", self.build("def transform(:", ok=False))
        (self.source / "collect.py").write_bytes(b"pass")
        self.assertIn("digest mismatch", self.build(KEEP, ok=False))


if __name__ == "__main__":
    unittest.main()
