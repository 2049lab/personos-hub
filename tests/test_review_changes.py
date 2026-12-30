"""Review synthetic pull requests against a committed, disposable Hub index."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from catalog import catalog

PREVIEW = dict(reads="Calendar", saves="Titles and dates", example="::warning::Example")
PROFILE = dict(format=1, kind="collector", collection=["scheduled"], id="garden", name="Garden",
               version="0.9.2", platforms=["macos"], capabilities=["sync"], permissions=["selected-files"],
               sources=["garden"], runtime=dict(type="file-profile-v1", extensions=["ics"]))


class ReviewChangesTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.env = dict(PATH=os.defpath, HOME=str(self.root), GIT_CONFIG_NOSYSTEM="1")
        self.git("init", "-q", "--template=")
        self.write(PROFILE)
        self.index = self.root / "index.json"
        self.index.write_bytes(catalog(self.root))
        self.base = self.commit_index()

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, env=self.env, timeout=10, text=True).strip()

    def commit_index(self):
        self.git("add", "index.json")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "Fixture")
        return self.git("rev-parse", "HEAD")

    def write(self, row, preview=PREVIEW):
        folder = self.root / "connectors" / row["id"]
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "connector.json").write_text(json.dumps(row))
        if preview:
            (folder / "disclosure.json").write_text(json.dumps(preview))

    def check(self, status=0, base=None):
        result = subprocess.run([sys.executable, "-IB", SCRIPTS / "review_changes.py", "--base", base or self.base,
                                 "--root", self.root], env=self.env, text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        self.assertNotIn("::warning::", result.stdout + result.stderr)
        return result.stdout + result.stderr

    def test_clean_and_metadata_only_do_not_modify_the_index(self):
        previous = self.index.read_bytes()
        self.assertIn("0 updated", self.check())
        self.write(dict(PROFILE, name="::warning::Renamed"), dict(PREVIEW, saves="Titles"))
        output = self.check()
        self.assertIn("UPDATED garden", output)
        self.assertIn("disclosure", output)
        self.assertEqual(self.index.read_bytes(), previous)

    def test_profile_scope_requires_a_numeric_version_increase(self):
        changed = dict(PROFILE, runtime=dict(type="file-profile-v1", extensions=["eml"]))
        self.write(changed)
        self.assertIn("increase version", self.check(1))
        self.write(dict(changed, version="0.10.0"))
        self.assertIn("0.9.2 -> 0.10.0", self.check())
        self.write(dict(PROFILE, sources=["garden", "watering"]))
        self.assertIn("sources", self.check(1))
        self.write(dict(PROFILE, version="0.9.1"))
        self.assertIn("downgrade", self.check(1))

    def test_scoped_worker_digest_and_permission_changes(self):
        folder = self.root / "connectors/garden"
        files = {}
        for name in ("collect.py", "account_scope.py"):
            path = folder / name
            path.write_text("raise RuntimeError('must never execute')\n")
            files["connectors/garden/" + name] = hashlib.sha256(path.read_bytes()).hexdigest()
        worker = dict(PROFILE, permissions=["local-client", "network"],
                      runtime=dict(type="python-worker-v1", files=files))
        self.write(worker)
        output = self.check(1)
        self.assertIn("+network", output)
        self.assertIn("-selected-files", output)
        self.index.write_bytes(catalog(self.root))
        self.base = self.commit_index()
        path = folder / "collect.py"
        path.write_text("raise SystemExit(9)\n")
        files["connectors/garden/collect.py"] = hashlib.sha256(path.read_bytes()).hexdigest()
        self.write(worker)
        self.assertIn("runtime", self.check(1))
        self.write(dict(worker, version="1.0.0"))
        self.assertIn("UPDATED garden", self.check())

    def test_new_collector_needs_a_preview_and_removal_is_visible(self):
        (self.root / "connectors/garden").rename(self.root / "retired")
        other = dict(PROFILE, id="herbs")
        self.write(other, preview=None)
        self.assertIn("disclosure.json", self.check(1))
        self.write(other)
        output = self.check()
        self.assertIn("ADDED herbs", output)
        self.assertIn("REMOVED garden", output)

    def test_source_only_collector_and_support_package(self):
        native = dict(PROFILE, id="soil")
        native.pop("runtime")
        self.write(native)
        self.write(dict(native, id="guide", kind="adapter", collection=[], capabilities=[]), preview=None)
        output = self.check()
        self.assertIn("ADDED soil", output)
        self.assertNotIn("guide", output)

    def test_adding_or_dropping_a_runtime_also_needs_a_version_bump(self):
        native = PROFILE.copy()
        native.pop("runtime")
        self.write(native)
        self.assertIn("increase version", self.check(1))
        self.index.write_bytes(catalog(self.root))
        self.base = self.commit_index()
        self.write(PROFILE)
        self.assertIn("increase version", self.check(1))
        self.write(dict(PROFILE, version="1.0.0"))
        self.assertIn("runtime", self.check())

    def test_removing_a_preview_requires_restoring_it(self):
        (self.root / "connectors/garden/disclosure.json").unlink()
        self.assertIn("disclosure.json", self.check(1))

    def test_invalid_base_and_catalog_fail_without_echoing_input(self):
        self.check(1, base="HEAD:some-file::warning::")
        self.check(1, base="0" * 40)
        self.write(dict(PROFILE, permissions=["::warning::unknown"]))
        self.check(1)
        self.index.write_text(json.dumps(dict(format=1, connectors=[dict(PROFILE, id="::warning::unknown")])))
        self.write(PROFILE)
        self.check(1, base=self.commit_index())
        loop = self.root / "connectors/garden/disclosure.json"
        loop.unlink()
        loop.symlink_to(loop.name)
        self.assertIn("Invalid current catalog", self.check(1))


if __name__ == "__main__":
    unittest.main()
