"""A catalog entry, its bilingual directory and the replayed release must stay in sync."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "scripts")]
import catalog
import check_docs
import community_docs
import connector
import test_worker_contract as workers


class CommunityTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.home = self.root / "README.md"
        self.zh = self.root / "README.zh-CN.md"
        self.home.write_text("# Hub\n\n## File imports\n")
        self.zh.write_text("# 市场\n\n## 文件导入\n")
        self.index = self.root / "index.json"
        (self.root / "listings").mkdir()
        self.example = dict(filename="garden.json", input='{"text":"Sample"}', expected="Sample")

    def add(self, slug, *, profile=False, name="Garden"):
        source = self.root / ("source-" + slug)
        connector.init(source, slug, ["ics"] if profile else None)
        package = self.root / "connectors" / slug
        package.parent.mkdir(exist_ok=True)
        (source / "connectors" / slug).rename(package)
        manifest = package / "connector.json"
        row = json.loads(manifest.read_bytes())
        if not profile:
            (source / "shared/publish.py").rename(package / "publish.py")
            files = row["runtime"]["files"]
            files[f"connectors/{slug}/publish.py"] = files.pop("shared/publish.py")
        row["name"] = name
        manifest.write_text(json.dumps(row))
        (package / "README.md").write_text("# Setup")
        listing = dict(publisher="Sky", repository="https://github.com/Sky/Garden", directory="",
                       revision="f" * 40, version=row["version"], digest=catalog.manifest_digest(row))
        (self.root / f"listings/{slug}.json").write_text(json.dumps(listing))
        self.index.write_bytes(catalog.catalog(self.root))
        return package

    def test_generated_tables_are_sorted_safe_repeatable_and_removable(self):
        originals = [p.read_bytes() for p in [self.home, self.zh]]
        self.add("window-seed", name='Garden](https://bad.invalid) ![x](y) | <img> @team')
        self.add("forest-calendar", profile=True, name="林中日历")
        with self.assertRaisesRegex(SystemExit, "Stale community table"):
            check_docs.check(self.root)
        community_docs.render(self.root)
        check_docs.check(self.root)
        for file, title in [(self.home, "## Community collectors"), (self.zh, "## 社区采集器")]:
            text = file.read_text()
            self.assertIn(title, text)
            self.assertIn("[林中日历]", text)
            self.assertLess(text.index("forest-calendar"), text.index("window-seed"))
            self.assertIn("[Sky](https://github.com/Sky/Garden)", text)
            self.assertIn(f"/commit/{'f' * 40}", text)
            for needle in ("bad.invalid", "<img>", "![x]", " | <", "@team"):
                self.assertNotIn(needle, text)
            community_docs.render(self.root)
            self.assertEqual(file.read_text(), text)
        self.zh.write_text(self.zh.read_text().replace("[Sky]", "[Other]"))
        with self.assertRaisesRegex(SystemExit, "Stale community table"):
            check_docs.check(self.root)
        data = json.loads(self.index.read_bytes())
        del data["listings"]
        self.index.write_text(json.dumps(data))
        community_docs.render(self.root)
        self.assertEqual([p.read_bytes() for p in [self.home, self.zh]], originals)

    def test_refuse_unsafe_links_and_unbalanced_markers_before_modifying_either_page(self):
        self.add("window-seed")
        before = self.home.read_bytes()
        self.zh.write_text(community_docs.START)
        with self.assertRaisesRegex(ValueError, "markers"):
            community_docs.render(self.root)
        self.assertEqual(before, self.home.read_bytes())
        data = json.loads(self.index.read_bytes())
        data["listings"]["window-seed"]["repository"] = "https://github.com/Sky/Garden)![bad](file:///bad)"
        self.index.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "github.com"):
            community_docs.render(self.root)

    def test_literal_example_cannot_supply_a_job_commands_or_arbitrary_paths(self):
        for name in ("../seeds.json", "/seeds.json", "collect.py", "wire.json", "a.Py", "a.pyc", "a.pth", "a/b.csv"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                community_docs.example_case(json.dumps(dict(self.example, filename=name)).encode())
        for fields in (dict(expected=" "), dict(input={}), dict(expected="A" * 257), dict(job={"token": "abc"}),
                       dict(cli=["command"]), dict(input="a" * 65536), dict(expected="a\nb")):
            with self.assertRaises(ValueError):
                community_docs.example_case(json.dumps(dict(self.example, **fields)).encode())
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            community_docs.example_case(b'{"input": "a", "input": "b"}')
        for depth in (1, 3000):
            with self.subTest(depth=depth), self.assertRaisesRegex(ValueError, "flat example"):
                community_docs.example_case(b"[" * depth + b"]" * depth)
        case = community_docs.example_case(json.dumps(self.example).encode())
        self.assertEqual(case, dict(job={}, file=("garden.json", b'{"text":"Sample"}'), expected="Sample"))

    def test_reviewed_cases_take_priority_and_missing_proof_fails(self):
        package = self.add("window-seed")
        sample = package / "example.json"
        owed = {"window-seed": {"expected": "Reviewed case"}}
        index = json.loads(self.index.read_bytes())
        with patch.object(workers, "ROOT", self.root):
            sample.unlink()
            self.assertEqual(workers.community_fixtures(index, owed), set())
            self.assertEqual(owed["window-seed"]["expected"], "Reviewed case")
            with self.assertRaisesRegex(ValueError, "Missing fixture"):
                workers.inventory("window-seed")
            sample.symlink_to(self.home)
            with self.assertRaisesRegex(ValueError, "Missing fixture"):
                workers.inventory("window-seed")

    def test_starter_release_replays_and_declarative_profile_checks_its_archive(self):
        self.add("window-seed")
        self.add("forest-calendar", profile=True)
        cases = {}
        with patch.object(workers, "ROOT", self.root):
            self.assertEqual(workers.community_fixtures(json.loads(self.index.read_bytes()), cases), {"forest-calendar"})
            self.assertEqual(set(cases), {"window-seed"})
            self.assertEqual(workers.inventory("window-seed"), cases)
            self.assertEqual(workers.verify(self, cases=cases), (1, 1))

    def test_network_and_scoped_workers_need_reviewed_cases(self):
        self.add("window-seed")
        index = json.loads(self.index.read_bytes())
        row = index["connectors"][0]
        with patch.object(workers, "ROOT", self.root):
            for special in ("network", "directory_scope.py", "repository_scope.py"):
                if special == "network":
                    row["permissions"] = ["local-client", "network"]
                else:
                    row["permissions"] = ["local-client", "selected-files"]
                    row["runtime"]["files"] = {
                        f"connectors/window-seed/{name}": "0" * 64 for name in ("collect.py", special)
                    }
                index["listings"]["window-seed"]["digest"] = catalog.manifest_digest(row)
                with self.subTest(special=special), self.assertRaisesRegex(ValueError, "Missing fixture"):
                    workers.community_fixtures(index, {})


if __name__ == "__main__":
    unittest.main()
