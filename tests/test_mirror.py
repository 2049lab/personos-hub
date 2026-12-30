"""Mirror only the bytes the publisher authorized, while keeping review offline."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import catalog
import mirror

SLUG = "garden-log"
REPOSITORY = "https://github.com/Example-Org/garden"
REVISION = "9b" * 20
PREFIX = f"connectors/{SLUG}/"
MARKER = dict(id=SLUG, market="2049lab/personos-hub", license="MIT")
DISCLOSURE = dict(reads="A JSON file", saves="Title and date", example="Plant basil.")
LICENSE = (ROOT / "LICENSE").read_bytes().replace(b"PersonOS contributors", b"Garden Club")
README = b"# Garden\n\n![demo](https://example.invalid/image)\n"
EXAMPLE = dict(filename="plant.json", input='{"title": "Basil"}', expected="Basil")


def encode(value):
    return json.dumps(value, ensure_ascii=False).encode()


class MirrorTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.source = {"LICENSE": LICENSE, "README.md": README, PREFIX + "PERSONOS.json": encode(MARKER),
                       PREFIX + "disclosure.json": encode(DISCLOSURE),
                       PREFIX + "collect.py": b"raise RuntimeError('must not execute')\n",
                       "shared/tools/helper.py": b"def example(): return 1\n"}
        self.row = dict(format=1, kind="collector", id=SLUG, name="[Garden](https://example.invalid/unsafe)",
                        platforms=["macos"], capabilities=["sync"], collection=["scheduled"], sources=[SLUG],
                        version="1.0.0", permissions=["local-client", "selected-files"],
                        runtime=dict(type="python-worker-v1", files={
                            k: sha256(v).hexdigest() for k, v in self.source.items() if k.endswith(".py")}))
        self.calls = []

    def build(self, directory=""):
        self.source[PREFIX + "connector.json"] = encode(self.row)
        paths = {f"{directory}/{p}" if directory else p: v for p, v in self.source.items()}

        def read(path, limit):
            self.calls.append((path, limit))
            if path not in paths:
                raise FileNotFoundError(path)
            return paths[path]

        return mirror.build(read, SLUG, REPOSITORY, directory, REVISION)

    def test_mirror_snapshot_is_deterministic_and_self_contained(self):
        self.source[PREFIX + "example.json"] = encode(EXAMPLE)
        directory = "packages/garden"
        listing, files = self.build(directory)
        self.assertEqual((listing, files), self.build(directory))
        self.assertTrue(all(p.startswith(directory + "/") for p, _ in self.calls))
        self.assertTrue(all(p.startswith(PREFIX) for p in files))
        self.assertEqual(files[PREFIX + "helper.py"], self.source["shared/tools/helper.py"])
        self.assertEqual(files[PREFIX + "collect.py"], self.source[PREFIX + "collect.py"])
        self.assertEqual(files[PREFIX + "LICENSE"], LICENSE)
        self.assertEqual(files[PREFIX + "UPSTREAM.txt"], README)
        self.assertEqual(files[PREFIX + "PERSONOS.json"], encode(MARKER))
        self.assertEqual(json.loads(files[PREFIX + "example.json"]), EXAMPLE)
        guide = files[PREFIX + "README.md"].decode()
        self.assertNotIn("example.invalid", guide)
        self.assertIn(f"{REPOSITORY}/tree/{REVISION}/{directory}", guide)
        self.assertIn(REPOSITORY + "/issues", guide)
        row = json.loads(files[PREFIX + "connector.json"])
        self.assertEqual(set(row["runtime"]["files"]), {PREFIX + "collect.py", PREFIX + "helper.py"})
        self.assertEqual(listing, dict(publisher="Example-Org", repository=REPOSITORY, directory=directory,
                                       revision=REVISION, version="1.0.0", digest=catalog.manifest_digest(row)))

    def test_file_profile_reads_no_code_or_test_payload(self):
        self.row.update(runtime=dict(type="file-profile-v1", extensions=["ics"]), permissions=["selected-files"])
        listing, files = self.build()
        self.assertEqual(listing["digest"], catalog.manifest_digest(self.row))
        self.assertFalse(any(p.endswith((".py", "example.json")) for p, _ in self.calls))
        self.assertFalse(any(p.endswith(".py") for p in files))

    def test_rejects_invalid_request_before_first_read(self):
        reader = Mock()
        for args in [("../bad", REPOSITORY, "", REVISION), (SLUG, "http://example.invalid", "", REVISION),
                     (SLUG, REPOSITORY, "../outer", REVISION), (SLUG, REPOSITORY, "", "main")]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                mirror.build(reader, *args)
        reader.assert_not_called()

    def test_requires_authorization_license_and_preview(self):
        for path, contents in [("PERSONOS.json", encode(dict(MARKER, id="other"))),
                               ("PERSONOS.json", encode(dict(MARKER, extra="field"))),
                               ("PERSONOS.json", encode(dict(MARKER, market="elsewhere"))),
                               ("PERSONOS.json", b'{"id":"x","id":"garden-log"}'),
                               ("disclosure.json", b"{}"), ("example.json", encode(dict(EXAMPLE, filename="../x"))),
                               ("disclosure.json", b" " * 4097 + encode(DISCLOSURE))]:
            with self.subTest(path=path), patch.dict(self.source, {PREFIX + path: contents}):
                with self.assertRaises(ValueError):
                    self.build()
        for invalid in (b"", b"MIT", LICENSE.replace(b"granted", b"denied")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.source["LICENSE"] = invalid
                self.build()

    def test_rejects_payload_escape_collision_digest_mismatch_and_bridge(self):
        paths = self.row["runtime"]["files"]
        for path in ("../collect.py", "connectors/other/collect.py", "shared/collect.py"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.row["runtime"]["files"] = dict(paths, **{path: "a" * 64})
                self.build()
            self.assertFalse(any(key == path for key, _ in self.calls))
        self.row["runtime"]["files"] = paths
        self.source["shared/tools/helper.py"] += b"# changed\n"
        with self.assertRaises(ValueError):
            self.build()
        self.row["permissions"] = ["local-client"]
        self.row["runtime"]["files"] = {PREFIX + SLUG + "_sync.py": "0" * 64, "shared/sync_catalog.py": "1" * 64}
        with self.assertRaises(ValueError):
            self.build()
        self.row.pop("runtime")
        with self.assertRaises(ValueError):
            self.build()
        self.row.update(id="other", runtime=dict(type="file-profile-v1", extensions=["ics"]),
                        permissions=["selected-files"])
        with self.assertRaises(ValueError):
            self.build()

    def test_unusable_files_and_missing_consent_do_not_get_mirrored(self):
        for name in ["README.md", "LICENSE", PREFIX + "PERSONOS.json", PREFIX + "disclosure.json"]:
            with self.subTest(name=name), patch.dict(self.source):
                del self.source[name]
                with self.assertRaises(FileNotFoundError):
                    self.build()
        for text in [b" ", b"\0", b"Hello\r\n", b"x" * (mirror.DOCUMENT_LIMIT + 1)]:
            with self.subTest(size=len(text)), self.assertRaises(ValueError):
                self.source["README.md"] = text
                self.build()

    def test_verification_checks_exact_members_listing_and_contents(self):
        listing, files = self.build()
        (self.root / PREFIX).mkdir(parents=True)
        descriptor = self.root / "listings" / (SLUG + ".json")
        descriptor.parent.mkdir()
        descriptor.write_bytes(encode(listing))
        for relative, data in files.items():
            (self.root / relative).write_bytes(data)
        mirror.verify(self.root, SLUG, listing, files)
        self.assertEqual(json.loads(catalog.catalog(self.root))["listings"], {SLUG: listing})

        def reject():
            with self.assertRaises(ValueError):
                mirror.verify(self.root, SLUG, listing, files)

        extra = self.root / PREFIX / "extra.py"
        extra.write_bytes(b"")
        reject()
        extra.unlink()
        descriptor.write_bytes(encode(dict(listing, revision="0" * 40)))
        reject()
        descriptor.write_bytes(b" " * 4096 + encode(listing))
        reject()
        descriptor.write_bytes(encode(listing))
        worker = self.root / PREFIX / "collect.py"
        worker.write_bytes(b"# hand edited")
        reject()
        worker.unlink()
        reject()
        copy = self.root / "copy.py"
        copy.write_bytes(files[PREFIX + "collect.py"])
        worker.symlink_to(copy)
        reject()

    def test_standalone_starter_can_be_promoted_without_hand_moving_helpers(self):
        source = self.root / "source"
        proc = subprocess.run([sys.executable, "-IB", ROOT / "scripts/connector.py", "init", source, SLUG],
                              timeout=15, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        (source / PREFIX / "PERSONOS.json").write_bytes(encode(MARKER))
        (source / "LICENSE").write_bytes(LICENSE)
        listing, files = mirror.build(lambda p, limit: (source / p).read_bytes(), SLUG, REPOSITORY, "", REVISION)
        self.assertEqual(listing["version"], "0.1.0")
        self.assertEqual(files[PREFIX + "publish.py"], (source / "shared/publish.py").read_bytes())


if __name__ == "__main__":
    unittest.main()
