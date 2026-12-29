"""Exercise the actual installation archive with disposable offline repositories."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
from package import build

EMAIL = "writer+work@example.invalid"
PERSONAL = "writer.home@example.invalid"


def account(email):
    return sha256(b"git-activity/" + email.lower().encode("ascii")).hexdigest()


class GitActivityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.out = self.base / "feed"
        self.out.mkdir()
        self.feed = self.out / "git-activity.posfeed"
        with ZipFile(build(ROOT, self.base, "git-activity")) as archive:
            for path in json.loads(archive.read("connector.json"))["runtime"]["files"]:
                (self.base / Path(path).name).write_bytes(archive.read(path))
        self.repo = self.init("Project One")

    def git(self, *args, email=EMAIL, **extra):
        env = dict(PATH="/usr/bin:/bin", HOME=str(self.base), GIT_CONFIG_NOSYSTEM="1",
                   GIT_CONFIG_GLOBAL="/dev/null", GIT_AUTHOR_EMAIL=email, GIT_AUTHOR_NAME="Writer",
                   GIT_COMMITTER_EMAIL=EMAIL, GIT_COMMITTER_NAME="Writer", **extra)
        return subprocess.check_output(["/usr/bin/git", *args], cwd=self.repo,
                                       env=env, timeout=8).decode().strip()

    def init(self, name):
        self.repo = self.base / name
        self.repo.mkdir()
        self.git("init", "--quiet", "--initial-branch=main", "--template=")
        return self.repo

    def commit(self, subject, **kwargs):
        self.git("commit", "--allow-empty", "-q", "-m", subject, "-m", "private-body", **kwargs)
        return self.git("rev-parse", "HEAD")

    def run_job(self, *repos, fail=False, account=EMAIL):
        job = dict(id="git-activity", output=str(self.out), account=account,
                   repositories=json.dumps(list(map(str, repos))))
        result = subprocess.run([sys.executable, "-IB", self.base / "collect.py"], cwd=self.out,
                                input=json.dumps(job).encode(), capture_output=True, timeout=15,
                                env={"HOME": str(self.base), "PATH": "", "GIT_DIR": "/untrusted"})
        self.assertEqual(result.stdout, b"")
        self.assertEqual(result.returncode, int(fail), result.stderr)
        if fail:
            self.assertNotIn(str(self.base).encode(), result.stderr)
            self.assertNotIn(EMAIL.encode(), result.stderr)
        else:
            self.assertEqual(result.stderr, b"")

    def test_local_branches_author_and_replay(self):
        first = self.repo
        self.commit("old", GIT_AUTHOR_DATE="2000-01-01T00:00:00Z")
        (first / "private-file.txt").write_text("private-line\n")
        self.git("add", "private-file.txt")
        root = self.commit("Design")
        self.git("branch", "alias")
        self.git("switch", "--quiet", "-c", "private-branch")
        feature = self.commit("Implement", email=EMAIL.upper())
        self.git("switch", "--quiet", "main")
        self.commit("Another user", email="not-" + EMAIL)
        self.git("pack-refs", "--all")
        self.git("switch", "--quiet", "--detach")
        detached = self.commit("Review")
        self.git("repack", "-adq")
        self.git("commit-graph", "write", "--reachable", "--split")
        second = self.init("Another")
        other = self.commit("Release")
        self.run_job(first, second)
        original = self.feed.read_text()
        rows = json.loads(original)
        self.assertCountEqual([row["id"] for row in rows], [root, feature, detached, other])
        self.assertTrue(all(row["source"] == "git-activity" for row in rows))
        self.assertIn("Project One", original)
        self.assertIn("Another", original)
        self.assertIn("+1", original)
        for value in (EMAIL, "private-", str(first), "Another user", "old"):
            self.assertNotIn(value, original)
        self.run_job(first, second)
        self.assertEqual(self.feed.read_text(), original)

    def test_empty_or_bad_selection(self):
        self.run_job(self.repo)
        self.assertFalse(self.feed.exists())
        self.commit("Skip", email="different@example.invalid")
        self.run_job(self.repo)
        self.assertFalse(self.feed.exists())
        self.commit("Valid")
        alias = self.base / "alias"
        alias.symlink_to(self.repo)
        for selected in ([], [alias], [self.repo, self.out], ["."], [self.repo] * 13):
            self.run_job(*selected, fail=True)
            self.assertFalse(self.feed.exists())
        (self.repo / ".git/objects/info/alternates").write_text(str(self.out))
        self.run_job(self.repo, fail=True)
        self.assertFalse(self.feed.exists())

    def test_explicit_authors_reuse_individual_account_identity(self):
        work = self.commit("Work")
        home = self.commit("Home", email=PERSONAL.upper())
        self.commit("Someone else", email="other-" + PERSONAL)
        self.run_job(self.repo, account=EMAIL)
        original, = json.loads(self.feed.read_bytes())
        self.assertEqual(original["account"], account(EMAIL))
        self.feed.unlink()

        aliases = ["writer@localhost", "notes+project@tools.example.invalid", "o'neil@example.invalid"]
        granted = [EMAIL.upper(), *aliases, PERSONAL]
        self.run_job(self.repo, account=" , ".join(granted))
        feeds = {p.name: p.read_bytes() for p in self.out.glob("*.posfeed")}
        self.assertEqual(len(feeds), 2)
        rows = {}
        for name, data in feeds.items():
            for forbidden in [EMAIL, PERSONAL, "Someone else"]:
                self.assertNotIn(forbidden.lower(), name + data.decode().lower())
            row, = json.loads(data)
            rows[row["id"]] = row
        self.assertEqual(rows[work], original)
        self.assertEqual(rows[home]["account"], account(PERSONAL))
        self.run_job(self.repo, account=PERSONAL.upper() + "," + EMAIL)
        self.assertEqual({p.name: p.read_bytes() for p in self.out.glob("*.posfeed")}, feeds)

    def test_all_authors_share_one_history_walk_and_one_scoped_detail_lookup(self):
        work = self.commit("Work")
        home = self.commit("Home", email=PERSONAL)
        skipped = self.commit("Other", email="other@example.invalid")
        with patch.object(sys, "path", sys.path.copy()), patch.dict(sys.modules):
            collect = runpy.run_path(str(self.base / "collect.py"))["collect"]
        git_log = Mock(wraps=collect.__globals__["git_log"])
        with patch.dict(collect.__globals__, git_log=git_log):
            collect(dict(id="git-activity", output=str(self.out), account=EMAIL + "," + PERSONAL,
                         repositories=json.dumps([str(self.repo)])))
        metadata, details = git_log.call_args_list
        self.assertIn("--max-count=5000", metadata.args)
        self.assertNotIn("--shortstat", metadata.args)
        self.assertIn("--no-walk=unsorted", details.args)
        self.assertCountEqual(details.args[-2:], [work, home])
        self.assertNotIn(skipped, details.args)

    def test_invalid_or_duplicate_author_rejects_entire_grant(self):
        self.commit("Must not publish")
        for value in ("", " ", "writer", "writer@", "a@b@c", "a b@c", "a@b;c", "a<@b", "a@中文",
                      "a@b\nother@c", "a@b\0", "a" * 253 + "@b", EMAIL.upper(), " " + EMAIL + " "):
            with self.subTest(value=value):
                self.run_job(self.repo, fail=True, account=EMAIL + "," + value)
                self.assertEqual(list(self.out.iterdir()), [])
        for grant in ("," + EMAIL, EMAIL + ",," + PERSONAL,
                      ",".join([EMAIL, *(f"alias{i}@local" for i in range(5))])):
            self.run_job(self.repo, fail=True, account=grant)
            self.assertEqual(list(self.out.iterdir()), [])

    def test_repository_commands_never_run(self):
        marker = self.base / "called"
        tool = self.base / "tool"
        tool.write_text(f'#!/bin/sh\ntouch "{marker}"\n')
        tool.chmod(0o755)
        (self.repo / ".gitattributes").write_text("* diff=private\n")
        self.git("add", ".gitattributes")
        self.commit("Merge https://private.invalid/project")
        for key in ("core.fsmonitor", "diff.external", "diff.private.textconv", "gpg.program"):
            self.git("config", key, str(tool))
        self.git("config", "log.showSignature", "true")
        self.git("config", "remote.origin.url", "https://private.invalid/project")
        self.run_job(self.repo)
        self.assertFalse(marker.exists())
        self.assertNotIn("private.invalid", self.feed.read_text())

    def test_repository_scope_and_linked_objects(self):
        self.commit("Example")
        self.run_job("invalid/tmp/" + self.repo.name, fail=True)
        self.run_job(self.repo / ".." / self.repo.name, fail=True)
        self.out = self.repo
        self.run_job(self.repo, fail=True)
        self.assertFalse((self.repo / "git-activity.posfeed").exists())
        self.out = self.base / "feed"
        path = next((self.repo / ".git/objects").glob("??/*"))
        alternate = self.base / "outside"
        path.rename(alternate)
        path.symlink_to(alternate)
        self.run_job(self.repo, fail=True)
        self.assertFalse(self.feed.exists())

    def test_limits_and_remote_refs(self):
        self.commit("Start")
        self.git("switch", "-q", "-c", "temporary")
        remote = self.commit("Remote only")
        self.git("update-ref", "refs/remotes/origin/test", remote)
        self.git("switch", "-q", "main")
        self.git("branch", "-D", "temporary")
        self.git("pack-refs", "--all")
        self.run_job(self.repo)
        self.assertNotIn(remote, self.feed.read_text())
        for index in range(101):
            self.commit(f"Review {index}")
        self.run_job(self.repo)
        self.assertEqual(len(json.loads(self.feed.read_text())), 100)
        self.feed.unlink()
        self.commit("Other author", email=PERSONAL)
        self.run_job(self.repo, account=EMAIL + "," + PERSONAL)
        rows = [row for path in self.out.glob("*.posfeed") for row in json.loads(path.read_bytes())]
        self.assertEqual(len(rows), 100)
