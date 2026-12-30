"""Offline checks for unlisted candidates and the legacy resource catalog."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

PACKAGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKAGE))
from providers import sync


class ProviderTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.providers = self.root / "providers"
        self.fixtures = self.root / "fixtures"
        self.icons = self.root / "resources/Icons"
        self.order = self.root / "provider-order.json"
        self.candidates = self.root / "candidates.json"
        self.catalog = self.root / "resources/catalog.json"
        for folder in (self.providers, self.fixtures, self.icons):
            folder.mkdir(parents=True)
        self.slugs = ["gmail", "sayver", "blackbaud"]
        for slug in self.slugs:
            folder = self.fixtures if slug == "sayver" else self.providers
            source = PACKAGE / folder.name / f"{slug}.json"
            shutil.copyfile(source, folder / source.name)
            shutil.copyfile(PACKAGE / "resources/Icons" / f"{slug}.png", self.icons / f"{slug}.png")
        self.order.write_text(json.dumps(self.slugs), encoding="utf-8")
        self.review = dict(id="gmail", collection=[], records="My mail", missing="Incremental sync")
        self.candidates.write_text(json.dumps(dict(format=1, candidates=[self.review])))
        sync(self.root, write=True)

    def test_candidate_review_precedes_generation(self):
        before = self.catalog.read_bytes()
        for candidates in ([self.review, self.review], [dict(self.review, id="sayver")],
                           [dict(self.review, id="blackbaud")], [dict(self.review, missing="")],
                           [dict(self.review, collection=["scheduled"])]):
            self.candidates.write_text(json.dumps(dict(format=1, candidates=candidates)))
            with self.subTest(candidates=candidates), self.assertRaises(ValueError):
                sync(self.root, write=True)
            self.assertEqual(self.catalog.read_bytes(), before)

    def test_host_keeps_legacy_providers_separate_from_candidates(self):
        host = json.loads(self.catalog.read_bytes())
        self.assertEqual([row["slug"] for row in host], self.slugs)
        self.assertEqual(host[1]["direct"], "sayver.example.invalid")
        self.assertEqual(host[0], json.loads((self.providers / "gmail.json").read_bytes()))

    def test_deterministic_output_requires_explicit_regeneration(self):
        expected = self.catalog.read_bytes()
        before = self.candidates.read_bytes()
        self.catalog.write_bytes(b"[]")
        with self.assertRaisesRegex(ValueError, "Stale"):
            sync(self.root)
        self.assertEqual(self.catalog.read_bytes(), b"[]")
        sync(self.root, write=True)
        self.assertEqual(self.catalog.read_bytes(), expected)
        self.assertEqual(self.candidates.read_bytes(), before)
        self.assertEqual(sync(self.root), (1, 1))

    def test_order_is_exhaustive_and_unique(self):
        for order in ([], self.slugs[1:], self.slugs + ["gmail"], self.slugs + ["missing"]):
            self.order.write_text(json.dumps(order), encoding="utf-8")
            with self.subTest(order=order), self.assertRaises(ValueError):
                sync(self.root, write=True)

    def test_fixture_cannot_be_promoted_by_moving_it(self):
        (self.fixtures / "sayver.json").rename(self.providers / "sayver.json")
        with self.assertRaises(ValueError):
            sync(self.root, write=True)

    def test_catalog_cannot_override_oauth_client_name(self):
        path = self.fixtures / "sayver.json"
        row = json.loads(path.read_bytes())
        path.write_text(json.dumps(dict(row, consentName="Different App")))
        with self.assertRaisesRegex(ValueError, "Unknown fields"):
            sync(self.root, write=True)

    def test_duplicate_slug_across_directories(self):
        shutil.copyfile(self.providers / "gmail.json", self.fixtures / "gmail.json")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            sync(self.root, write=True)

    def test_invalid_definitions(self):
        path = self.providers / "gmail.json"
        row = json.loads(path.read_bytes())
        for changes in ({"slug": "other"}, {"category": "unknown"}, {"args": []}, {"collection": ["sync"]},
                        {"direct": "example.invalid", "path": "/mcp"}):
            path.write_text(json.dumps(dict(row, **changes)), encoding="utf-8")
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                sync(self.root, write=True)
        path.write_text('{"slug":"gmail",' + json.dumps(row)[1:], encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            sync(self.root, write=True)

    def test_icons_match_every_slug_exactly(self):
        icon = self.icons / "gmail.png"
        extra = self.icons / "other.png"
        shutil.copyfile(icon, extra)
        with self.assertRaisesRegex(ValueError, "Unmatched"):
            sync(self.root, write=True)
        extra.unlink()
        icon.unlink()
        with self.assertRaisesRegex(ValueError, "Unmatched"):
            sync(self.root, write=True)
        icon.write_bytes(b"not an image")
        with self.assertRaisesRegex(ValueError, "PNG"):
            sync(self.root, write=True)

    def test_links_rejected_before_writing_either_output(self):
        for path in (self.providers, self.order, self.providers / "gmail.json", self.icons,
                     self.icons / "gmail.png", self.fixtures, self.catalog, self.candidates):
            with self.subTest(path=path.name):
                saved = path.rename(self.root / "saved")
                path.symlink_to(saved, target_is_directory=saved.is_dir())
                with self.assertRaises(ValueError):
                    sync(self.root, write=True)
                path.unlink()
                saved.rename(path)


class ReviewTest(unittest.TestCase):
    def test_review_covers_each_route_once(self):
        review = (PACKAGE / "review.md").read_text(encoding="utf-8")
        services = {p.stem: json.loads(p.read_bytes()) for p in (PACKAGE / "providers").glob("*.json")}
        slugs = re.findall(r"\]\(providers/(\w+)\.json\)", review)
        self.assertCountEqual(slugs, list(services))
        groups = re.split(r"^## ", review, flags=re.M)[1:]
        for group in groups:
            count = int(re.search(r"\((\d+)\)$", group.splitlines()[0])[1])
            self.assertEqual(count, group.count("](providers/"))
        candidates = json.loads((PACKAGE / "candidates.json").read_bytes())["candidates"]
        self.assertCountEqual([s for s in slugs if f"providers/{s}.json" in groups[0]],
                              [row["id"] for row in candidates])
        self.assertCountEqual([s for s in slugs if f"providers/{s}.json" in groups[-1]],
                              [slug for slug, row in services.items() if "tool" not in row])

    @unittest.skipUnless(sys.platform == "darwin", "ImportFormat requires macOS")
    def test_export_profiles(self):
        connectors = PACKAGE.parent
        parsers = sorted((connectors / "file-import/mac").glob("ImportFormat*.swift"))
        with tempfile.TemporaryDirectory() as stage:
            binary = Path(stage) / "export-profiles"
            subprocess.run(["xcrun", "swiftc", *parsers, PACKAGE / "tests/ExportProfilesCheck.swift",
                            "-o", binary], check=True, timeout=90)
            subprocess.run([binary, connectors], check=True, timeout=15)
