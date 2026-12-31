"""Community listings bind an author's pinned release to one installable manifest."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import catalog
import connector


PROFILE = dict(format=1, id="garden", kind="collector", name="花园", version="0.1.0",
               platforms=["macos"], permissions=["selected-files"], sources=["garden"],
               collection=["scheduled"], capabilities=["sync"],
               runtime={"type": "file-profile-v1", "extensions": ["ics"]})
PREVIEW = dict(reads="Events", saves="Titles and dates", example="Garden club · May 2")
REPO = "https://github.com/Garden-Team/Collect.Notes"


def listing(row):
    encoded = json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return dict(publisher="Garden-Team", repository=REPO, directory="packages/garden",
                revision="1a" * 20, version=row["version"], digest=sha256(encoded.encode()).hexdigest())


class ListingTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.package = self.root / "connectors" / "garden"
        self.package.mkdir(parents=True)
        self.manifest = self.package / "connector.json"
        self.manifest.write_text(json.dumps(PROFILE))
        self.preview = self.package / "disclosure.json"
        self.preview.write_text(json.dumps(PREVIEW))
        self.path = self.root / "listings" / "garden.json"
        self.path.parent.mkdir()
        self.path.write_text(json.dumps(listing(PROFILE)))

    def test_official_catalog_admits_reviewed_community_and_support_separately(self):
        adapter = self.root / "connectors/helper"
        adapter.mkdir()
        row = dict(PROFILE, id="helper", kind="adapter", capabilities=[], collection=[])
        row.pop("runtime")
        (adapter / "connector.json").write_text(json.dumps(row))

        with patch.object(catalog, "OFFICIAL_ROOT", self.root), patch.object(catalog, "OFFICIAL_COLLECTORS", set()):
            index = json.loads(catalog.catalog(self.root))
            self.assertEqual(set(index["listings"]), {"garden"})
            self.assertEqual([row["id"] for row in index["support"]], ["helper"])
            self.path.unlink()
            with self.assertRaisesRegex(ValueError, "reviewed catalog: garden"):
                catalog.catalog(self.root)
        self.assertEqual([row["id"] for row in catalog.collectors(json.loads(catalog.catalog(self.root)))], ["garden"])

    def test_publication_cannot_take_over_a_reviewed_official_id(self):
        with patch.object(catalog, "OFFICIAL_ROOT", self.root), patch.object(catalog, "OFFICIAL_COLLECTORS", {"garden"}):
            with self.assertRaisesRegex(ValueError, "reviewed catalog: garden"):
                catalog.catalog(self.root)
            self.path.unlink()
            self.assertEqual(json.loads(catalog.catalog(self.root))["connectors"][0]["id"], "garden")

    def test_listing_is_separate_from_the_unchanged_manifest(self):
        item = listing(PROFILE)
        index = json.loads(catalog.catalog(self.root))
        self.assertEqual(index["listings"], {"garden": item})
        row = dict(PROFILE, manifest="connectors/garden/connector.json")
        self.assertEqual(index["connectors"], [row])
        self.assertEqual(catalog.manifest_digest(row), item["digest"])
        self.assertEqual(catalog.validate_listing(item, row), item)
        self.assertEqual(catalog.validate_origin(REPO, "", item["revision"]), item["publisher"])
        self.path.unlink()
        self.assertNotIn("listings", json.loads(catalog.catalog(self.root)))

    def test_update_does_not_drop_publisher_or_repin_changed_code(self):
        module = self.package / "collect.py"
        script = b"raise AssertionError('Do not execute')\n"
        module.write_bytes(script)
        files = {"connectors/garden/collect.py": sha256(script).hexdigest()}
        row = dict(PROFILE, permissions=["selected-files", "local-client"],
                   runtime={"type": "python-worker-v1", "files": files})
        self.manifest.write_text(json.dumps(row))
        self.path.write_text(json.dumps(listing(row)))
        connector.update(self.root)
        index = self.root / "index.json"
        self.assertEqual(json.loads(index.read_bytes())["listings"]["garden"], listing(row))
        before = (self.manifest.read_bytes(), index.read_bytes())
        module.write_bytes(script + b"\n")
        with self.assertRaisesRegex(ValueError, "digest"):
            connector.update(self.root)
        self.assertEqual((self.manifest.read_bytes(), index.read_bytes()), before)

    def test_unpinned_or_untrusted_locations(self):
        item = listing(PROFILE)
        for repository in ("http://github.com/Org/r", "https://github.com.evil.invalid/a/b",
                           "https://user@github.com/Org/r", "https://github.com/org/../repo",
                           "https://github.com/org/..", "https://github.com/Org-/repo",
                           "https://github.com/orga--team/repo", REPO + "?ref=main", REPO + "/",
                           REPO + ".GiT", REPO + "#branch", REPO + "%2frev", None, []):
            with self.subTest(repository=repository), self.assertRaises(ValueError):
                catalog.validate_origin(repository, "", item["revision"])
        for directory in ("../secrets", "/path", "./sub", "a//b", "foo/", ".GiT/config",
                          "%2e%2e", "a\\b", "a/../b", "a b", "a" * 256, [], None):
            with self.subTest(directory=directory), self.assertRaises(ValueError):
                catalog.validate_origin(REPO, directory, item["revision"])
        for revision in ("main", "v1.0.0", "f" * 39, "a" * 41, "A" * 40, [], 1):
            with self.subTest(revision=revision), self.assertRaises(ValueError):
                catalog.validate_origin(REPO, "", revision)

    def test_fields_cannot_override_release_identity(self):
        item = listing(PROFILE)
        for value in ([], None, dict(item, publisher="garden-team"), dict(item, version="9.0.0"),
                      dict(item, digest="0" * 64), dict(item, name="Garden"),
                      {key: value for key, value in item.items() if key != "revision"}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                catalog.validate_listing(value, PROFILE)
        with self.assertRaises(ValueError):
            catalog.validate_listing(item, dict(PROFILE, manifest="../connector.json"))

    def test_unknown_missing_duplicate_and_oversized_listings_fail_closed(self):
        self.path.rename(self.path.with_name("orphan.json"))
        with self.assertRaises(ValueError):
            catalog.catalog(self.root)
        self.path.with_name("orphan.json").rename(self.path)
        valid = self.path.read_text()
        for data in ('{"publisher":"other",' + valid[1:], valid + " " * 4096):
            self.path.write_text(data)
            with self.assertRaises(ValueError):
                catalog.catalog(self.root)
        self.path.write_text(valid)
        self.preview.unlink()
        with self.assertRaises(ValueError):
            catalog.catalog(self.root)

    def test_links_are_rejected_before_updates(self):
        other = self.root / "private.json"
        self.path.rename(other)
        self.path.symlink_to(other)
        for action in (catalog.catalog, connector.update):
            with self.assertRaises(ValueError):
                action(self.root)
        self.path.unlink()
        self.path.hardlink_to(other)
        with self.assertRaises(ValueError):
            catalog.catalog(self.root)
        sibling = self.root / "other"
        self.path.parent.rename(sibling)
        self.path.parent.symlink_to(sibling, target_is_directory=True)
        with self.assertRaises(ValueError):
            connector.update(self.root)

    def test_mirrors_cannot_claim_native_bridges_or_use_shared_paths(self):
        native = {key: value for key, value in PROFILE.items() if key != "runtime"}
        bridge = {"connectors/garden/garden_sync.py": "a" * 64, "shared/sync_catalog.py": "b" * 64}
        worker = {"connectors/garden/collect.py": "a" * 64, "shared/publish.py": "b" * 64}
        for row in (native,
                    dict(PROFILE, permissions=["local-client"],
                         runtime={"type": "python-worker-v1", "files": bridge}),
                    dict(PROFILE, permissions=["selected-files", "local-client"],
                         runtime={"type": "python-worker-v1", "files": worker})):
            catalog.validate(row)
            with self.assertRaises(ValueError):
                catalog.validate_listing(listing(row), row)


if __name__ == "__main__":
    unittest.main()
