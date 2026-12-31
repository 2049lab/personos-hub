"""Exercise the standalone community CLI, using generated files and no accounts."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

TOOL = Path(__file__).resolve().parents[1] / "scripts/connector.py"


class StandaloneHubTests(unittest.TestCase):
    def setUp(self):
        self.work = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.root = self.work / "hub"
        self.slug = "demo-garden"
        self.source = self.root / "connectors" / self.slug
        self.manifest = self.source / "connector.json"
        self.preview = self.source / "disclosure.json"
        self.worker = self.source / "collect.py"
        self.expected = self.root / "fixtures" / self.slug / "expected.posfeed"
        self.index = self.root / "index.json"

    def cli(self, *args, ok=True, cwd=None):
        result = subprocess.run([sys.executable, "-IB", TOOL, *args], cwd=cwd or self.work,
                                capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout.strip() if ok else result.stderr

    def init(self, *args):
        self.cli("init", self.root, self.slug, *args)

    def test_submission_requires_the_author_to_opt_in(self):
        self.init()
        self.assertFalse((self.source / "PERSONOS.json").exists())
        self.assertFalse((self.root / "LICENSE").exists())
        self.assertNotIn("listings", json.loads(self.index.read_bytes()))
        self.assertEqual(json.loads((self.source / "PERSONOS.example.json").read_bytes()),
                         dict(id=self.slug, market="2049lab/personos-hub", license="MIT"))
        guide = (self.root / "README.md").read_text()
        for part in ["PERSONOS.example.json", "PERSONOS.json", "MIT", "LICENSE", "template=publish.yml"]:
            self.assertIn(part, guide)
        example = json.loads((self.source / "example.json").read_bytes())
        self.assertEqual(example["filename"], "plant.json")
        self.assertEqual(example["input"], self.expected.with_name("input.json").read_text())
        self.assertEqual(example["expected"], json.loads(self.expected.read_bytes())[0]["text"])

    def test_worker_lifecycle_and_immutable_zip(self):
        self.init()
        self.cli("check", self.root)
        self.cli("fixture", self.expected)
        result = self.cli("test", self.root, self.slug, "--trust-worker")
        self.assertIn("1 synthetic record", result)
        self.assertIn("stable replay", result)
        self.assertIn("missing input", result)
        archive = Path(self.cli("pack", self.root, self.slug))
        before = archive.read_bytes()
        self.cli("pack", self.root, self.slug)
        with ZipFile(archive) as bundle:
            self.assertEqual(sorted(bundle.namelist()), ["connector.json", "connectors/demo-garden/collect.py",
                                                          "shared/publish.py"])
        self.worker.write_text(self.worker.read_text() + "\n# New converter version\n")
        self.cli("check", self.root, ok=False)
        self.cli("pack", self.root, self.slug, ok=False)
        self.cli("update", self.root)
        self.cli("check", self.root)
        row = json.loads(self.manifest.read_bytes())
        self.assertEqual(row["runtime"]["files"]["connectors/demo-garden/collect.py"],
                         hashlib.sha256(self.worker.read_bytes()).hexdigest())
        self.cli("pack", self.root, self.slug, ok=False)
        self.assertEqual(archive.read_bytes(), before)
        row["version"] = "0.1.1"
        self.manifest.write_text(json.dumps(row))
        self.cli("update", self.root)
        next_zip = Path(self.cli("pack", self.root, self.slug, "--output", self.work / "packages"))
        self.assertEqual(next_zip.name, "demo-garden-0.1.1.zip")

    def test_missing_input_must_fail_without_publishing(self):
        self.init()
        # Return a valid feed for both reads, then simulate a broken error handler.
        worker = ("import json, sys\nfrom pathlib import Path\n"
                  "request = json.load(sys.stdin)\n"
                  "if Path(request['input']).exists():\n"
                  f"    Path('record.posfeed').write_bytes({self.expected.read_bytes()!r})\n"
                  "    sys.exit(0)\n"
                  "print('SENSITIVE', file=sys.stderr)\n")
        for action in [
            "sys.exit(0)",
            "sys.exit(2)",
            "Path('stale.posfeed').touch()",
            "Path('.hidden.posfeed').touch()",
        ]:
            with self.subTest(action=action):
                self.worker.write_text(worker + action + "\nsys.exit(1)\n")
                self.cli("update", self.root)
                message = self.cli("test", self.root, self.slug, "--trust-worker", ok=False)
                self.assertIn("missing input", message)
                self.assertNotIn("SENSITIVE", message)
                self.assertTrue(self.expected.with_name("input.json").is_file())

    def test_generated_guide_runs_from_the_new_project(self):
        self.init()
        guide = (self.root / "README.md").read_text()
        self.assertIn("Window garden", guide)
        self.assertIn("Plant basil.", guide)
        self.assertIn("full user permissions", guide)
        self.assertNotIn(str(self.work), guide)
        self.assertNotIn(str(TOOL.parent), guide)
        for args in [("check", "."), ("fixture", f"fixtures/{self.slug}/expected.posfeed"),
                     ("test", ".", self.slug, "--trust-worker"), ("pack", ".", self.slug)]:
            self.assertIn("python3.11 -IB ../personos-hub/scripts/connector.py " + " ".join(args), guide.splitlines())
            self.cli(*args, cwd=self.root)
        self.assertTrue((self.root / "dist" / f"{self.slug}-0.1.0.zip").is_file())

    def test_documented_sibling_hub_and_preview_updates(self):
        tools = self.work / "tools"
        tools.mkdir()
        self.cli("init", "../hub", self.slug, cwd=tools)
        self.cli("check", "../hub", cwd=tools)
        preview = json.loads(self.preview.read_bytes())
        self.assertIn("JSON", preview["reads"])
        self.assertIn(json.loads(self.expected.read_bytes())[0]["title"], preview["example"])
        self.assertEqual(json.loads(self.index.read_bytes())["disclosures"], {self.slug: preview})
        archive = Path(self.cli("pack", "../hub", self.slug, cwd=tools))
        original = archive.read_bytes()
        preview["example"] = "Window garden · Check soil moisture."
        self.preview.write_text(json.dumps(preview))
        self.cli("check", "../hub", ok=False, cwd=tools)
        self.cli("update", "../hub", cwd=tools)
        self.assertEqual(json.loads(self.index.read_bytes())["disclosures"], {self.slug: preview})
        self.cli("pack", "../hub", self.slug, cwd=tools)
        self.assertEqual(archive.read_bytes(), original)
        self.cli("check", "../hub/connectors/..", cwd=tools, ok=False)

    def test_existing_hub_without_preview_remains_compatible(self):
        self.init()
        self.preview.unlink()
        self.cli("update", self.root)
        self.assertNotIn("disclosures", json.loads(self.index.read_bytes()))
        self.cli("check", self.root)
        self.cli("test", self.root, self.slug, "--trust-worker")
        archive = Path(self.cli("pack", self.root, self.slug))
        with ZipFile(archive) as bundle:
            self.assertNotIn("disclosure.json", bundle.namelist())

    def test_invalid_preview_blocks_manifest_and_index_changes(self):
        self.init()
        before = self.manifest.read_bytes(), self.index.read_bytes()
        self.worker.write_bytes(self.worker.read_bytes() + b"\n")
        self.preview.write_text('{"reads":"Selected files"}')
        self.cli("update", self.root, ok=False)
        self.assertEqual((self.manifest.read_bytes(), self.index.read_bytes()), before)
        self.preview.unlink()
        self.preview.symlink_to(self.work / "missing.json")
        self.cli("update", self.root, ok=False)
        self.assertEqual((self.manifest.read_bytes(), self.index.read_bytes()), before)

    def test_profile_previews_follow_the_exact_selection(self):
        for extension in "eml mbox ics vcf vcard md markdown enex vtt srt csv tsv html htm posfeed".split():
            with self.subTest(extension=extension):
                root = self.work / extension
                self.cli("init", root, self.slug, "--extensions", extension)
                disclosure = json.loads((root / "index.json").read_bytes())["disclosures"][self.slug]
                self.assertIn("." + extension, disclosure["reads"].split())
                self.assertTrue((root / "fixtures" / self.slug / ("sample." + extension)).is_file())
                self.cli("check", root)

    def test_repository_scope_never_uses_the_single_file_runner(self):
        self.init()
        scope = self.source / "repository_scope.py"
        scope.write_text("# Verified local repository scope\n")
        row = json.loads(self.manifest.read_bytes())
        row["runtime"]["files"][scope.relative_to(self.root).as_posix()] = hashlib.sha256(scope.read_bytes()).hexdigest()
        self.manifest.write_text(json.dumps(row))
        self.cli("update", self.root)
        message = self.cli("test", self.root, self.slug, "--trust-worker", ok=False)
        self.assertIn("repositories", message)

    def test_profile_has_no_python_payload(self):
        self.init("--extensions", "csv", "tsv")
        guide = (self.root / "README.md").read_text()
        self.assertIn(f"fixtures/{self.slug}/sample.csv", guide)
        self.assertIn(f"pack . {self.slug}", guide)
        self.assertNotIn("--trust-worker", guide)
        self.assertNotIn("expected.posfeed", guide)
        self.assertFalse(self.worker.exists())
        self.assertTrue((self.source / "PERSONOS.example.json").exists())
        self.assertFalse((self.source / "PERSONOS.json").exists())
        self.assertFalse((self.source / "example.json").exists())
        reads = json.loads(self.preview.read_bytes())["reads"]
        self.assertIn(".csv", reads)
        self.assertIn(".tsv", reads)
        self.assertTrue((self.root / "fixtures" / self.slug / "sample.csv").is_file())
        self.cli("update", self.root)
        archive = Path(self.cli("pack", self.root, self.slug))
        with ZipFile(archive) as bundle:
            self.assertEqual(bundle.namelist(), ["connector.json"])
            row = json.loads(bundle.read("connector.json"))
            self.assertEqual(row["runtime"], {"type": "file-profile-v1", "extensions": ["csv", "tsv"]})
        self.cli("test", self.root, self.slug, "--trust-worker", ok=False)

    def test_read_only_commands_never_execute_even_imports(self):
        self.init()
        marker = self.work / "executed"
        code = f"from pathlib import Path\nPath({str(marker)!r}).touch()\n"
        self.worker.write_text(code)
        (self.root / "shared/publish.py").write_text(code)
        (self.root / "catalog.py").write_text(code)
        self.cli("update", self.root)
        self.cli("check", self.root)
        self.cli("fixture", self.expected)
        self.cli("pack", self.root, self.slug)
        self.cli("test", self.root, self.slug, ok=False)
        self.cli("test", self.root, self.slug, "--trust", ok=False)
        self.assertFalse(marker.exists())

    def test_drift_and_bad_fixture(self):
        self.init()
        self.expected.write_text('[{"text":"SENSITIVE"}]')
        self.assertNotIn("SENSITIVE", self.cli("fixture", self.expected, ok=False))
        self.cli("test", self.root, self.slug, "--trust-worker", ok=False)
        self.index.write_bytes(b"{}")
        self.cli("check", self.root, ok=False)
        self.assertEqual(self.index.read_bytes(), b"{}")
        self.cli("update", self.root)
        self.cli("check", self.root)

    def test_refuses_links_and_ambiguous_basenames(self):
        self.init()
        original = self.manifest.read_bytes()
        ref = self.work / "other.py"
        self.worker.rename(ref)
        self.worker.symlink_to(ref)
        self.cli("update", self.root, ok=False)
        self.cli("pack", self.root, self.slug, ok=False)
        self.assertEqual(self.manifest.read_bytes(), original)
        self.worker.unlink()
        ref.rename(self.worker)
        row = json.loads(original)
        row["runtime"]["files"]["shared/collect.py"] = "0" * 64
        self.manifest.write_text(json.dumps(row))
        self.cli("update", self.root, ok=False)
        self.manifest.write_bytes(original)
        self.index.unlink()
        self.index.symlink_to(ref)
        self.cli("update", self.root, ok=False)
        self.assertFalse(ref.exists())

    def test_non_destructive_init_and_path_validation(self):
        self.cli("init", self.root, "../escape", ok=False)
        self.cli("init", self.root, self.slug, "--extensions", "csv", "vtt", ok=False)
        self.assertFalse(self.root.exists())
        self.init()
        before = self.worker.read_bytes()
        self.cli("init", self.root, self.slug, ok=False)
        self.assertEqual(self.worker.read_bytes(), before)
        self.cli("pack", self.root, "../escape", ok=False)
        alias = self.work / "alias"
        alias.symlink_to(self.root)
        self.cli("init", alias / "child", self.slug, ok=False)
        self.cli("pack", self.root, self.slug, "--output", alias, ok=False)


if __name__ == "__main__":
    unittest.main()
