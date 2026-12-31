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
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import check_docs
import connector
from bundle import bundle
from catalog import OFFICIAL_COLLECTORS, OFFICIAL_UNLISTED, catalog, collectors, validate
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

    def test_connection_preview_is_bound_to_the_current_catalog_row(self):
        path = self.package / "disclosure.json"
        preview = dict(reads="Input records", saves="Title and date", example="Plant basil")
        path.write_text(json.dumps(preview))
        index = json.loads(catalog(self.root))
        self.assertEqual(index["disclosures"], {self.package.name: preview})
        self.assertNotIn("disclosure", collectors(index)[0])
        for invalid in ([], {}, preview | {"extra": 1}, preview | {"reads": "a" * 63},
                        preview | {"saves": " "}, preview | {"example": "one\ntwo"}):
            path.write_text(json.dumps(invalid))
            with self.assertRaises(ValueError):
                catalog(self.root)
        path.unlink()
        path.symlink_to(self.manifest)
        with self.assertRaises(ValueError):
            catalog(self.root)

    def test_official_previews_cover_all_collectors(self):
        index = json.loads((SCRIPTS.parent / "index.json").read_bytes())
        self.assertEqual(set(index["disclosures"]), {r["id"] for r in collectors(index)})

    def test_unlisted_packages_keep_their_sources_out_of_the_public_market(self):
        root = SCRIPTS.parent
        index = json.loads(catalog(root))
        published = {r["id"] for r in collectors(index) + index["support"]}
        sources = {p.parent.name for p in (root / "connectors").glob("*/connector.json")}
        self.assertEqual(sources - published, OFFICIAL_UNLISTED)
        self.assertTrue(OFFICIAL_COLLECTORS.isdisjoint(OFFICIAL_UNLISTED))
        self.assertEqual({row["id"] for row in collectors(index)} - index.get("listings", {}).keys(), OFFICIAL_COLLECTORS)
        self.assertTrue({"googlemeet", "gadgetbridge", "task-feed", "trello", "bear", "lichess", "mastodon"} <= OFFICIAL_UNLISTED)
        self.assertTrue(OFFICIAL_UNLISTED.isdisjoint(index["disclosures"]))
        self.assertTrue(OFFICIAL_UNLISTED.isdisjoint(index.get("listings", {})))

    def test_public_release_archives_exclude_unlisted_collectors(self):
        root = SCRIPTS.parent
        output = self.root / "release"
        index = json.loads((root / "index.json").read_bytes())
        expected = {f"{row['id']}-{row['version']}.zip" for row in collectors(index) if "runtime" in row}
        self.assertEqual(bundle(root, output), len(expected))
        self.assertEqual({p.name for p in output.glob("*.zip")}, expected)
        result = subprocess.run([sys.executable, "-IB", SCRIPTS / "package.py", "--output", output, "task-feed"],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("no longer published", result.stderr)
        self.assertFalse(list(output.glob("task-feed-*.zip")))

    def test_staged_updates_preserve_unlisting_without_affecting_independent_markets(self):
        folder = self.root / "connectors/task-feed"
        folder.mkdir()
        row = dict(self.row, id=folder.name, collection=["scheduled"], capabilities=["sync"],
                   runtime=dict(type="file-profile-v1", extensions=["posfeed"]))
        (folder / "connector.json").write_text(json.dumps(row))
        preview = folder / "disclosure.json"
        preview.write_text(json.dumps(dict(reads="Events", saves="Title", example="Gardening")))
        self.assertIn(folder.name, json.loads(catalog(self.root))["disclosures"])
        with patch("catalog.OFFICIAL_ROOT", self.root.resolve()), patch("catalog.OFFICIAL_COLLECTORS", {self.row["id"]}):
            connector.update(self.root.resolve())
            self.assertEqual(set(connector.check(self.root.resolve())), {self.row["id"]})
            self.assertNotIn(folder.name, json.loads((self.root / "index.json").read_bytes()).get("disclosures", {}))
            preview.write_text("{}")
            with self.assertRaisesRegex(ValueError, "reads"):
                catalog(self.root)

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
        self.assertEqual(collectors(expected), expected["connectors"])

    def test_scoped_permissions_and_mutually_exclusive_forms(self):
        def check(*paths, permissions, **changes):
            row = dict(self.row, collection=["scheduled"], capabilities=["sync"], permissions=permissions,
                       runtime=dict(type="python-worker-v1", files={path: "1" * 64 for path in paths}))
            validate(row | changes)

        standard = ["local-client", "network"]
        selected = ["local-client", "selected-files"]
        local = ["local-client"]
        entry = "connectors/sample-1/collect.py"
        for name, required in (("local_scope.py", local), ("session_scope.py", standard),
                               ("directory_scope.py", selected), ("account_scope.py", standard)):
            marker = f"shared/modules/{name}"
            check(entry, marker, permissions=required)
            check("shared/collect.py", f"connectors/sample-1/{name}", permissions=required[::-1])
            for permissions in (local, selected, standard, ["network"], ["local-client", "network", "selected-files"]):
                if permissions != required:
                    with self.subTest(marker=marker, permissions=permissions), self.assertRaises(ValueError):
                        check(entry, marker, permissions=permissions)
            for files, changes in (
                ([marker], {}), ([entry, f"connectors/other/{name}"], {}),
                ([entry, marker], dict(collection=["triggered"])),
                ([entry, marker], dict(capabilities=["import", "sync"])),
                ([entry, marker, f"connectors/sample-1/{name}"], {}),
                ([entry, marker, "shared/cli_account.py"], {}),
                ([entry, marker, "shared/repository_scope.py"], {}),
                ([entry, marker, "shared/gitlab_instance.py"], {}),
                ([entry, marker, "shared/session_scope.py" if name == "account_scope.py" else "shared/account_scope.py"], {}),
            ):
                with self.subTest(files=files, changes=changes), self.assertRaises(ValueError):
                    check(*files, permissions=required, **changes)

    def write_worker(self, slug, marker, permissions):
        folder = self.root / "connectors" / slug
        folder.mkdir(exist_ok=True)
        files = {}
        for name in ("collect.py", marker):
            path = folder / name
            path.write_bytes(b"raise SystemExit('must not execute')\n")
            files[path.relative_to(self.root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
        row = dict(self.row, id=slug, collection=["scheduled"], permissions=permissions, capabilities=["sync"],
                   runtime=dict(type="python-worker-v1", files=files))
        (folder / "connector.json").write_text(json.dumps(row))

    def test_scoped_catalog_and_distribution(self):
        net = ["local-client", "network"]
        self.write_worker("gitlab", "gitlab_instance.py", net)
        self.write_worker("abc", "local_scope.py", ["local-client"])
        self.write_worker("session", "session_scope.py", net)
        self.write_worker("workspace", "directory_scope.py", ["local-client", "selected-files"])
        self.write_worker("personal", "account_scope.py", net)
        self.cli("--write")
        self.cli("--require", "sample-1", "gitlab", "session", "abc", "personal", "workspace")
        index = json.loads((self.root / "index.json").read_bytes())
        self.assertEqual([item["id"] for item in index["connectors"]], ["gitlab", "sample-1"])
        self.assertEqual([item["id"] for item in index["scoped"]], ["abc", "personal", "session", "workspace"])
        self.assertEqual(index["support"], [])
        all_ids = ["abc", "gitlab", "personal", "sample-1", "session", "workspace"]
        self.assertEqual([item["id"] for item in collectors(index)], all_ids)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            collectors(dict(index, scoped=index["connectors"]))

        root = self.root.resolve()
        rows = connector.check(root)
        self.assertEqual(list(rows), all_ids)
        with patch.object(connector, "TOOLS", root / "scripts"), self.assertRaisesRegex(ValueError, "distinct"):
            connector.init(root / "other", "session", None)
        with self.assertRaisesRegex(ValueError, "directory"):
            connector.test_worker(root, rows["workspace"])
        self.assertEqual(bundle(root, root / "out"), 5)
        for slug in (item["id"] for item in index["scoped"]):
            archive = root / "out" / f"{slug}-1.0.2.zip"
            self.assertEqual(archive.read_bytes(), connector.pack(root, slug, None).read_bytes())
        (root / "README.md").write_text("[Sample](connectors/sample-1/) [GitLab](connectors/gitlab/)")
        with self.assertRaisesRegex(SystemExit, "missing collector link for personal"):
            check_docs.check(root)

    def test_scoped_only_hub(self):
        self.write_worker(self.package.name, "local_scope.py", ["local-client"])
        index = json.loads(catalog(self.root))
        self.assertEqual(index["connectors"], [])
        self.assertEqual(index["support"], [])
        self.assertEqual(collectors(index), index["scoped"])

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
