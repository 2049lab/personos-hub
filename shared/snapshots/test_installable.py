"""Run the same isolated entry point as the Mac from each manifest's declared files."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from catalog import manifest


class InstallableTests(unittest.TestCase):
    def stage(self, name):
        base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (base / "out").mkdir()
        spec = json.loads((ROOT / "connectors" / name / "connector.json").read_bytes())["runtime"]
        for rel, expected in spec["files"].items():
            source = (ROOT / rel).read_bytes()
            self.assertEqual(hashlib.sha256(source).hexdigest(), expected)
            dest = base / Path(rel).name
            self.assertFalse(dest.exists())
            dest.write_bytes(source)
        return base

    def test_package_entry(self):
        base = self.stage("telegram")
        export = base / "chat.json"
        export.write_text(json.dumps({"name": "Garden", "id": 331, "type": "personal_chat", "messages": [{
            "type": "message", "id": 3, "from": "Botanist", "text": "Plant basil.", "date_unixtime": "1764414000"
        }]}))
        job = dict(id="telegram", output=str(base / "out"), account="test", input=str(export))
        result = subprocess.run([sys.executable, "-IB", base / "collect.py"], cwd=base / "out",
                                input=json.dumps(job).encode(), capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(b"basil", result.stdout + result.stderr)
        row, = json.loads((base / "out/telegram.posfeed").read_bytes())
        self.assertIn("Plant basil.", row["text"])
        self.assertEqual(row["source"], "telegram")

    def test_modules_are_self_contained(self):
        # Previously installed workers still need their declared modules after delisting.
        seen = set()
        for path in sorted((ROOT / "connectors").glob("*/connector.json")):
            row = manifest(path)
            files = row.get("runtime", {}).get("files", {})
            if not any(path.endswith("/collect.py") for path in files):
                continue
            name = row["id"]
            base = self.stage(name)
            modules = [Path(path).stem for path in files]
            subprocess.run([sys.executable, "-IB", "-c",
                            "import sys;sys.path.insert(0,sys.argv[1]);import " + ",".join(modules), base],
                           check=True, timeout=10, cwd=base / "out")
            seen.add(name)
        self.assertTrue({"github", "telegram", "googlecalendar", "spotify", "trello", "logseq"} <= seen)
