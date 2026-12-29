"""Exercise the catalog contract against disposable repositories."""
from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from catalog import catalog, validate
from package import build


class CatalogTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.package = self.root / "connectors" / "sample-1"
        self.package.mkdir(parents=True)
        self.manifest = self.package / "connector.json"
        self.row = dict(format=1, kind="collector", collection=["triggered"], id=self.package.name, name="Sample", version="1.0.2",
                        platforms=["macos"], capabilities=["import"],
                        permissions=["selected-files"], sources=["sample_data"])
        self.write(self.row)

    def write(self, row):
        self.manifest.write_text(json.dumps(row), encoding="utf-8")

    def cli(self, *args, success=True):
        result = subprocess.run([sys.executable, "-IB", SCRIPTS / "catalog.py", "--root", self.root, *args],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0 if success else 1, result.stderr)
        return result.stderr

    def test_host_selection(self):
        self.cli("--write")
        self.cli("--require", "sample-1")
        self.assertIn("Missing required packages: unknown",
                      self.cli("--require", "sample-1", "unknown", success=False))

    def test_sorted_index_preserves_shared_sources_and_relative_paths(self):
        other = self.package.with_name("agent")
        other.mkdir()
        row = dict(self.row, id=other.name, name="Agent", kind="access", collection=[], capabilities=["request-read"],
                   permissions=["approved-excerpts"])
        (other / "connector.json").write_text(json.dumps(row), encoding="utf-8")
        expected = {"format": 1, "connectors": [
            dict(self.row, manifest="connectors/sample-1/connector.json"),
        ], "support": [dict(row, manifest="connectors/agent/connector.json")]}
        self.assertEqual(json.loads(catalog(self.root)), expected)

    def test_profiles_cannot_add_code_or_mix_parsers(self):
        profile = dict(self.row, collection=["scheduled"], capabilities=["sync"])
        valid = {"type": "file-profile-v1", "extensions": ["ics"]}
        self.write(dict(profile, runtime=valid))
        catalog(self.root)
        for spec in (dict(valid, command="tool"), dict(valid, extensions=["md", "ics"]),
                     dict(valid, extensions=["py"]), dict(valid, extensions=["md", "md"]),
                     dict(valid, extensions=[]), {"type": "unknown"}, None):
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                self.write(dict(profile, runtime=spec))
                catalog(self.root)
        self.write(dict(profile, runtime=valid, permissions=["network"]))
        with self.assertRaises(ValueError):
            catalog(self.root)

    def test_worker_entry_and_permission_contracts(self):
        def check(slug, *names, permissions=("local-client", "network"), modes=("scheduled",), caps=("sync",)):
            spec = dict(type="python-worker-v1", files={path: "1" * 64 for path in names})
            validate(dict(self.row, id=slug, collection=list(modes), permissions=list(permissions),
                          capabilities=list(caps), runtime=spec))

        check("garden", "shared/collect.py")
        check("garden", "connectors/garden/collect.py", "connectors/garden/cli_account.py")
        check("garden", "connectors/garden/garden_sync.py", "shared/sync_catalog.py", permissions=["local-client"])
        for slug in ("garden", "weflow"):
            for files, changes in [
                (["shared/run.py"], {}),
                (["shared/collect.py", "shared/other/collect.py"], {}),
                (["shared/collect.py"], dict(modes=["triggered"])),
                (["shared/collect.py"], dict(caps=["sync", "import"])),
                (["shared/collect.py"], dict(permissions=["local-client", "network", "selected-files"])),
                (["shared/collect.py"], dict(permissions=["local-client"])),
                ([f"connectors/{slug}/{slug}_sync.py", "shared/sync_catalog.py"], {}),
            ]:
                with self.subTest(slug=slug, files=files, changes=changes), self.assertRaises(ValueError):
                    check(slug, *files, **changes)

    def test_worker_requires_declared_bytes_and_regular_files(self):
        worker = self.package / "collect.py"
        worker.write_bytes(b"raise SystemExit(1)\n")
        (self.package / "extra.txt").write_text("never shipped")
        name = worker.relative_to(self.root).as_posix()
        digest = hashlib.sha256(worker.read_bytes()).hexdigest()
        spec = {"type": "python-worker-v1", "files": {name: digest}}
        row = dict(self.row, runtime=spec, capabilities=["sync"], collection=["scheduled"],
                   permissions=["local-client", "network"])
        self.write(row)
        catalog(self.root)
        destination = self.root / "out"
        archive = build(self.root, destination, self.row["id"])
        before = archive.read_bytes()
        with zipfile.ZipFile(archive) as result:
            self.assertEqual(result.namelist(), ["connector.json", name])
        self.assertEqual(before, build(self.root, destination, self.row["id"]).read_bytes())
        worker.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            catalog(self.root)
        worker.unlink()
        worker.symlink_to(self.package / "extra.txt")
        with self.assertRaises(ValueError):
            build(self.root, destination, self.row["id"])
        for target in ["../run.py", "connectors/other/run.py", "/run.py"]:
            spec["files"] = {target: digest}
            self.write(row)
            with self.assertRaises(ValueError):
                catalog(self.root)

    def test_index_requires_explicit_refresh(self):
        index = self.root / "index.json"
        self.assertIn("index.json", self.cli(success=False))
        self.assertFalse(index.exists())
        self.cli("--write")
        before = index.read_bytes()
        self.cli()
        self.cli("--write")
        self.assertEqual(index.read_bytes(), before)
        self.write(dict(self.row, version="1.0.3"))
        self.assertIn("index.json", self.cli(success=False))
        self.assertEqual(index.read_bytes(), before)
        self.cli("--write")
        self.cli()

    def test_invalid_manifests(self):
        for changes in (
            {"format": True}, {"format": 2}, {"id": "mismatch"}, {"entrypoint": "run"},
            {"name": "Hidden\nline"}, {"version": "01.2.3"}, {"platforms": []},
            {"platforms": ["desktop"]}, {"capabilities": ["execute"]}, {"permissions": ["all"]},
            {"sources": ["same", "same"]}, {"sources": ["../path"]}, {"sources": [42]},
            {"kind": "bogus"}, {"kind": "access"}, {"kind": "adapter"},
            {"collection": []}, {"collection": ["on-demand"]}, {"collection": ["scheduled", "scheduled"]},
            {"capabilities": ["query"]}, {"capabilities": ["preview"]},
            {"capabilities": ["request-read"]}, {"permissions": ["approved-excerpts"]},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.write(dict(self.row, **changes))
                catalog(self.root)

    def test_duplicate_keys_and_oversized_manifest(self):
        valid = json.dumps(self.row)
        for text in ('{"format": 1,' + valid[1:], valid + " " * 65536):
            self.manifest.write_text(text, encoding="utf-8")
            with self.assertRaises(ValueError):
                catalog(self.root)

    def test_no_symlinks_into_or_out_of_packages(self):
        alias = self.package.with_name("alias")
        alias.symlink_to(self.package, target_is_directory=True)
        with self.assertRaises(ValueError):
            catalog(self.root)
        alias.unlink()
        saved = self.manifest.rename(self.root / "saved.json")
        self.manifest.symlink_to(saved)
        with self.assertRaises(ValueError):
            catalog(self.root)

    def test_write_refuses_linked_index(self):
        (self.root / "index.json").symlink_to(self.manifest)
        before = self.manifest.read_bytes()
        self.assertIn("symlink", self.cli("--write", success=False))
        self.assertEqual(self.manifest.read_bytes(), before)
