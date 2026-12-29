"""A market package build must be complete, deterministic and independent of runtime execution."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from bundle import bundle
from catalog import catalog


class BundleTests(unittest.TestCase):
    def test_reproducible_packages_and_stale_index(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        source = root / "connectors/example"
        source.mkdir(parents=True)
        row = dict(id="example", name="Events", kind="collector", format=1, version="1.0.0", platforms=["macos"],
                   permissions=["selected-files"], collection=["scheduled"], capabilities=["sync"], sources=["demo"],
                   runtime=dict(type="file-profile-v1", extensions=["ics"]))
        (source / "connector.json").write_text(json.dumps(row))
        (root / "index.json").write_bytes(catalog(root))
        for name in ("first", "second"):
            self.assertEqual(bundle(root, root / name), 1)
        for name in ("example-1.0.0.zip", "SHA256SUMS"):
            self.assertEqual((root / "first" / name).read_bytes(), (root / "second" / name).read_bytes())
        with self.assertRaises(ValueError):
            bundle(root, root / "first")
        (root / "index.json").write_text("{}")
        with self.assertRaises(ValueError):
            bundle(root, root / "third")
        self.assertFalse((root / "third").exists())
