"""Exercise author submissions, release proposals and publisher continuity on disposable repositories."""
from __future__ import annotations

from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import catalog
import connector
import submit

REPO = "https://github.com/Example-Author/notes"
SLUG = "garden-log"
REV = "ab" * 20
NEXT = "ac" * 20


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(redirect_stdout(io.StringIO()))
        self.top = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.root = self.top / "market"
        self.author = self.top / "source"
        connector.init(self.root, "sample-import", ["ics"])
        connector.init(self.author, SLUG, None)
        self.package = self.author / "connectors" / SLUG
        (self.package / "PERSONOS.example.json").rename(self.package / "PERSONOS.json")
        shutil.copyfile(ROOT / "LICENSE", self.author / "LICENSE")
        for name, title in [("README.md", "File imports"), ("README.zh-CN.md", "文件导入")]:
            (self.root / name).write_text(f"# Hub\n\n## {title}\n")
        self.git("init", "--quiet", "--template=")
        self.base = self.commit()
        self.output = self.top / "proposals"
        self.pin = self.enterContext(patch.object(submit.upstream, "resolve", return_value=REV))
        self.authorized = self.enterContext(patch.object(submit.upstream, "verify_publication"))
        self.enterContext(patch.object(submit.upstream, "reader", return_value=self.read))

    def read(self, path, limit):
        data = (self.author / path).read_bytes()
        self.assertLessEqual(len(data), limit)
        return data

    def git(self, *args):
        return submit.git(self.root, *args).decode().strip()

    def commit(self):
        self.git("add", ".")
        self.git("-c", "user.name=Test", "-c", "user.email=example@example.invalid",
                 "commit", "--quiet", "-m", "Synthetic release")
        return self.git("rev-parse", "HEAD")

    def bump(self):
        path = self.package / "connector.json"
        row = json.loads(path.read_bytes())
        row["version"] = "0.1.1"
        submit.write_json(path, row)
        self.pin.return_value = NEXT

    def test_request_only_creates_patch_then_reproducible_review(self):
        legacy = (f"### Repository / 仓库\n\n{REPO}\n\n### Collector ID / 采集器 ID\n\n{SLUG}\n\n"
                  "### Release / 发布版本\n\nlatest\n\n### Directory / 子目录\n\n_No response_\n\n"
                  "### Verification / 采集验证\n\nSample title")
        form = (ROOT / ".github/ISSUE_TEMPLATE/publish.yml").read_text(encoding="utf-8")
        labels = [line.split(":", 1)[1].strip() for line in form.splitlines() if line.lstrip().startswith("label:")]
        answers = (REPO, SLUG, "latest", "_No response_", "Sample title")
        body = "\n\n".join(f"### {label}\n\n{answer}" for label, answer in zip(labels, answers, strict=True))

        def request(text):
            return submit.parse_request(dict(issue=dict(title="[Publish] Garden", body=text)))

        self.assertEqual(request(body), request(legacy.replace("\n", "\r\n")))
        for bad in (body.replace(REPO, "file:///tmp/a"), body.replace(SLUG, "../not-a-package"),
                    body.replace("_No response_", ".."), body + "\n### Other\nInjected",
                    body.replace("### Directory", "### Directory / 子目录"),
                    body.replace("### Release", "### Repository")):
            with self.assertRaises(ValueError):
                request(bad)
        target = self.top / "release.patch"
        submit.prepare(self.root, **request(body), patch=target)
        self.authorized.assert_called_once_with(REPO, REV)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.git("apply", "--index", str(target))
        submit.verify(self.root, self.base)
        self.assertIn("Example-Author", (self.root / "README.zh-CN.md").read_text())
        guide = self.root / "connectors" / SLUG / "UPSTREAM.txt"
        guide.write_text("tampered")
        with self.assertRaises(ValueError):
            submit.verify(self.root, self.base)

    def test_update_scanner_is_read_only_and_resolves_only_stable_versions(self):
        submit.prepare(self.root, slug=SLUG, repository=REPO)
        base = self.commit()
        with patch.object(submit.upstream, "latest", return_value="v0.1.1"):
            submit.updates(self.root, self.output)
            self.assertFalse(self.output.exists())
            # A monorepo may have published only a different collector.
            self.pin.return_value = NEXT
            submit.updates(self.root, self.output)
            self.assertFalse(self.output.exists())
            self.bump()
            submit.updates(self.root, self.output)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.git("apply", "--index", str(self.output / (SLUG + ".patch")))
        submit.verify(self.root, base)
        listing = json.loads((self.root / "index.json").read_bytes())["listings"][SLUG]
        self.assertEqual((listing["revision"], listing["version"]), (NEXT, "0.1.1"))

    def test_ownership_transfer_requires_record_and_retirement_preserves_id(self):
        submit.prepare(self.root, slug=SLUG, repository=REPO)
        previous = self.commit()
        other = "https://github.com/Other/notes"
        self.bump()
        with self.assertRaises(ValueError):
            submit.prepare(self.root, slug=SLUG, repository=other)
        submit.prepare(self.root, slug=SLUG, repository=other, transfer=17)
        submit.verify(self.root, previous)
        base = self.commit()
        submit.prepare(self.root, slug=SLUG, retire=True)
        submit.verify(self.root, base)
        self.commit()
        self.assertTrue((self.root / "retired" / (SLUG + ".json")).exists())
        self.assertNotIn("listings", json.loads((self.root / "index.json").read_bytes()))
        with self.assertRaises(ValueError):
            submit.prepare(self.root, slug=SLUG, repository=REPO)

    def test_no_overwrite_on_missing_authorization_or_uncommitted_edits(self):
        with self.assertRaises(ValueError):
            submit.prepare(self.root, slug="sample-import", repository=REPO)
        self.authorized.side_effect = ValueError("untrusted")
        with self.assertRaises(ValueError):
            submit.prepare(self.root, slug=SLUG, repository=REPO)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.authorized.side_effect = None
        submit.prepare(self.root, slug=SLUG, repository=REPO)
        self.commit()
        with self.assertRaises(ValueError):
            submit.prepare(self.root, slug=SLUG, repository=REPO)
        self.bump()
        local = self.root / "connectors" / SLUG / "notes.txt"
        local.write_text("keep this file")
        with self.assertRaises(ValueError):
            submit.prepare(self.root, slug=SLUG)
        self.assertEqual(local.read_text(), "keep this file")


if __name__ == "__main__":
    unittest.main()
