"""Each legacy entry needs exactly one disposition independent of the Mac package count."""
import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from catalog import OFFICIAL_UNLISTED, collectors


class CoverageTest(unittest.TestCase):
    def test_native_mac_collectors_declare_local_sync_without_a_runtime(self):
        index = json.loads((ROOT / "index.json").read_bytes())
        packages = {row["id"]: row for row in index["connectors"]}
        for slug, name, sources in (
            ("apple-planner", "Calendar & Reminders", ["calendar", "reminders"]),
            ("apple-mail", "Mail", ["mail"]),
            ("apple-contacts", "Contacts", ["contacts"]),
        ):
            with self.subTest(slug=slug):
                self.assertIn(slug, packages)
                entry = packages[slug]
                self.assertEqual(entry["name"], name)
                self.assertEqual(entry["sources"], sources)
                self.assertEqual(entry["platforms"], ["macos"])
                self.assertEqual(entry["collection"], ["scheduled"])
                self.assertEqual(entry["capabilities"], ["sync"])
                self.assertEqual(entry["permissions"], ["local-client"])
                self.assertNotIn("runtime", entry)
                self.assertNotIn(slug, index.get("listings", {}))

    def test_personal_fields_are_optional_in_native_collection_previews(self):
        previews = json.loads((ROOT / "index.json").read_bytes())["disclosures"]
        self.assertIn("7 天", previews["apple-mail"]["reads"])
        self.assertEqual(previews["apple-mail"]["saves"], "主题、收件时间、可用时的原邮件链接，可选发件人")
        self.assertIn("分组", previews["apple-contacts"]["reads"])
        self.assertEqual(previews["apple-contacts"]["saves"], "姓名和组织，可分别选择电话和邮箱")

    def test_routing(self):
        providers = {p.stem for p in (ROOT / "connectors/cloud-apps/providers").glob("*.json")}
        packages = collectors(json.loads((ROOT / "index.json").read_bytes()))
        network = {p["id"] for p in packages if "network" in p["permissions"]}
        review = (ROOT / "docs/coverage.zh-CN.md").read_text()
        seen = set()
        for line in review.splitlines():
            if line.startswith("## "):
                section = line[3:]
            original = re.search(r"providers/([a-z0-9_]+)\.json", line)
            if not original:
                continue
            slug = original.group(1)
            self.assertNotIn(slug, seen)
            seen.add(slug)
            match = re.search(r"connectors/([a-z0-9-]+)/README\.md", line)
            if section == "仍未接入":
                self.assertIsNone(match, slug)
                continue
            self.assertIsNotNone(match, slug)
            self.assertEqual(match.group(1) in OFFICIAL_UNLISTED, section == "已下架", slug)
            self.assertEqual(match.group(1) in network, section in {"已实现直连", "重复入口"}, slug)
        self.assertEqual(providers, seen)

    def test_mac_display_names_and_offline_sources(self):
        index = json.loads((ROOT / "index.json").read_bytes())
        published = {row["id"]: row for row in collectors(index) if row["id"] not in index.get("listings", {})}
        for slug, title in (("apple-notes", "Apple Notes"), ("things", "Things")):
            self.assertEqual(published[slug]["name"], title)
        self.assertEqual({slug for slug, row in published.items() if "network" in row["permissions"]}, set())

    def test_installation_tables_only_link_accounts(self):
        index = json.loads((ROOT / "index.json").read_bytes())
        packages = collectors(index)
        community = set(index.get("listings", {}))
        network = {p["id"] for p in packages if "network" in p["permissions"]} - community
        for row in packages:
            slug = row["id"]
            guide = ROOT / "connectors" / slug / "README.md"
            self.assertTrue(guide.is_file(), f"Missing collector setup guide for {slug}")
        for name, section in [
            ("README.md", "Scheduled account connections"),
            ("README.zh-CN.md", "账号直连"),
        ]:
            text = (ROOT / name).read_text()
            heading = "### " + section + "\n"
            self.assertEqual(text.count(heading), int(bool(network)))
            listing = text.partition(heading)[2].split("\n## ", 1)[0]
            for slug in community:
                self.assertEqual(text.count(f"](connectors/{slug}/)"), 1, slug)
            links = re.findall(r"\]\(connectors/([a-z0-9-]+)/\)", listing)
            self.assertEqual(set(links), network)
            self.assertEqual(len(links), len(network))
