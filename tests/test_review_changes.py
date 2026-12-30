"""Review synthetic pull requests against a committed, disposable Hub index."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from catalog import catalog, manifest_digest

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
        self.git("add", "index.json", *(folder for folder in ("retired", "transfers") if (self.root / folder).exists()))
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
        (self.root / "connectors/garden").rename(self.root / "archive")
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

    def community(self, version="1.0.0", revision="a", owner="First", directory="", slug="herbs"):
        row = dict(PROFILE, id=slug, version=version)
        self.write(row)
        listing = dict(publisher=owner, repository=f"https://github.com/{owner}/flowers", directory=directory,
                       revision=revision * 40, version=version, digest=manifest_digest(row))
        self.write_record(f"listings/{slug}.json", listing)
        return listing

    def write_record(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data))
        return path

    def save(self):
        self.index.write_bytes(catalog(self.root))
        self.base = self.commit_index()

    def test_new_listing_and_pinned_release_updates(self):
        self.community()
        self.assertIn("PUBLISHER herbs First", self.check())
        self.save()
        self.write_record("connectors/herbs/disclosure.json", dict(PREVIEW, saves="More fields"))
        self.assertIn("upstream", self.check(1))
        self.community(revision="b")
        self.assertIn("higher version", self.check(1))
        self.community(version="1.0.1")
        self.assertIn("new revision", self.check(1))
        self.community(version="1.0.1", revision="b")
        self.assertIn("PUBLISHER herbs First", self.check())

    def test_official_and_community_ids_are_disjoint(self):
        self.community(slug="garden")
        self.assertIn("official", self.check(1))
        (self.root / "listings/garden.json").unlink()
        self.community()
        self.save()
        (self.root / "listings/herbs.json").unlink()
        self.assertIn("official", self.check(1))
        support = dict(PROFILE, id="herbs", kind="adapter", collection=[], capabilities=[])
        support.pop("runtime")
        self.write(support, preview=None)
        (self.root / "connectors/herbs/disclosure.json").unlink()
        self.assertIn("official", self.check(1))
        self.save()
        self.community(version="2.0.0")
        self.assertIn("official", self.check(1))

    def test_retirement_requires_exact_tombstone_and_reserves_id(self):
        original = self.community()
        self.save()
        (self.root / "listings/herbs.json").unlink()
        shutil.rmtree(self.root / "connectors/herbs")
        self.assertIn("retired/herbs.json", self.check(1))
        self.write_record("retired/herbs.json", dict(original, version="9.0.0"))
        self.check(1)
        marker = self.write_record("retired/herbs.json", original)
        self.assertIn("RETIRED herbs", self.check())
        self.save()
        self.check()
        self.community(version="2.0.0", revision="c")
        self.assertIn("reserved", self.check(1))
        (self.root / "listings/herbs.json").unlink()
        self.assertIn("reserved", self.check(1))
        shutil.rmtree(self.root / "connectors/herbs")
        marker.write_bytes(marker.read_bytes() + b"\n")
        self.assertIn("immutable", self.check(1))
        marker.unlink()
        self.assertIn("immutable", self.check(1))

    def test_transfer_requires_both_releases_and_a_review_issue(self):
        original = self.community()
        self.save()
        updated = self.community("1.1.0", "b", owner="Other")
        path = f"transfers/herbs/{updated['revision']}.json"
        self.assertIn(path, self.check(1))
        approval = "https://github.com/2049lab/personos-hub/issues/42"
        for invalid in ("::warning::", approval + "?x", approval[:-2] + "0", approval.replace("2049lab", "else")):
            self.write_record(path, {"from": original, "to": updated, "approval": invalid})
            self.check(1)
        self.write_record(path, {"from": updated, "to": original, "approval": approval})
        self.check(1)
        record = self.write_record(path, {"from": original, "to": updated, "approval": approval})
        self.assertIn("TRANSFER herbs First -> Other", self.check())
        self.save()
        self.check()
        record.unlink()
        self.assertIn("immutable", self.check(1))

    def test_directory_changes_are_transfers_even_for_the_same_owner(self):
        self.community()
        self.save()
        self.community("1.1.0", "b", directory="another")
        self.assertIn("transfers/herbs/", self.check(1))

    def test_history_rejects_unrelated_records_and_links(self):
        original = self.community()
        path = self.write_record("retired/unrelated.json", original)
        self.check(1)
        path.unlink()
        path.symlink_to(self.root / "listings/herbs.json")
        self.check(1)
        path.unlink()
        self.write_record("transfers/herbs/" + "a" * 40 + ".json", original)
        self.check(1)


if __name__ == "__main__":
    unittest.main()
