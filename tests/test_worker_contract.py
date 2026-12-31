"""Every scheduled snapshot must produce usable data from its actual installation archive."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
from importlib import import_module
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "scripts"), str(ROOT / "shared/snapshots")]
import catalog
from community_docs import EXAMPLE_LIMIT, example_case, is_single_file
from package import build
from publish import batch


GIT_AUTHOR = "river@example.invalid"
GIT_COMMITS = {"Garden tools": "Record garden rainfall", "Seed library": "Label spring seeds"}


def git_repositories(folder, commits):
    """Create local author and collaborator history without consulting system or user Git settings."""
    for name, subject in commits.items():
        repo = folder / name
        repo.mkdir()

        def git(*args):
            subprocess.run(
                ["/usr/bin/git", *args], cwd=repo, check=True, timeout=10, capture_output=True,
                env={"HOME": str(folder), "PATH": os.defpath, "GIT_CONFIG_NOSYSTEM": "1",
                     "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TERMINAL_PROMPT": "0"},
            )

        git("init", "--quiet", "--template=", "--initial-branch=main")
        (repo / "note.txt").write_text("Private fixture contents")
        git("add", "note.txt")
        git("-c", "user.name=River", "-c", f"user.email={GIT_AUTHOR}", "commit", "-m", subject)
        git("-c", "user.name=Sky", "-c", "user.email=sky@example.invalid",
            "commit", "--allow-empty", "-m", "Other contributor")


def community_fixtures(index, cases, only=None):
    """Preserve the reviewed host and service cases. Only single-file workers accept literal samples."""
    profiles = set()
    for row in catalog.collectors(index):
        slug = row["id"]
        if slug not in index.get("listings", {}) or (only is not None and slug != only):
            continue
        catalog.validate_listing(index["listings"][slug], row)
        if row["runtime"]["type"] == "file-profile-v1":
            # Declarative profiles can select only known host parsers. Check their actual archive.
            with tempfile.TemporaryDirectory() as folder:
                with ZipFile(build(ROOT, Path(folder), slug)) as archive:
                    manifest = {k: v for k, v in row.items() if k != "manifest"}
                    if archive.namelist() != ["connector.json"] or json.loads(archive.read("connector.json")) != manifest:
                        raise AssertionError(f"Unexpected profile ZIP for {slug}")
            profiles.add(slug)
        elif slug not in cases:
            sample = ROOT / "connectors" / slug / "example.json"
            if not (is_single_file(row) and sample.is_file() and sample.resolve() == sample
                    and sample.stat().st_nlink == 1 and sample.stat().st_size <= EXAMPLE_LIMIT):
                raise ValueError(f"Missing fixture for {slug!r}. Add a reviewed case to tests/cases_<group>.py.")
            cases[slug] = example_case(sample.read_bytes())
    return profiles


def inventory(only=None):
    index = json.loads((ROOT / "index.json").read_bytes())
    rows = catalog.collectors(index)
    # Keep full replay, denial and archive checks for earlier installations.
    unlisted = catalog.unlisted_for(ROOT)
    if unlisted.intersection(row["id"] for row in rows):
        raise AssertionError("Unlisted collector in the public catalog")
    rows.extend(catalog.manifest(ROOT / "connectors" / slug / "connector.json") for slug in sorted(unlisted))
    if only is not None:
        selected = next((row for row in rows if row["id"] == only), None)
        if selected is None:
            raise ValueError(f"Unknown collector {only!r}. Regenerate index.json after adding a collector.")
        files = selected.get("runtime", {}).get("files", {})
        if not any(path.endswith("/collect.py") for path in files):
            raise ValueError(f"{only!r} is not a snapshot worker. Run its host tests instead.")

    cases = {"git-activity": dict(job=dict(account=GIT_AUTHOR), repositories=GIT_COMMITS,
                                  expected=list(GIT_COMMITS.values()))}
    for path in sorted(HERE.glob("cases_*.py")):
        additions = import_module(path.stem).cases()
        duplicates = cases.keys() & additions.keys()
        if duplicates:
            raise AssertionError(f"Duplicate connector fixtures in {path.name}: {sorted(duplicates)}")
        cases.update(additions)
    listed_profiles = community_fixtures(index, cases, only)
    if only is not None:
        if only not in cases:
            raise ValueError(f"Missing fixture for {only!r}. Add it to tests/cases_<group>.py.")
        return {only: cases[only]}

    # These go through separate host tests. A new or reclassified entry must have a test owner.
    native = {"agent-sessions", "app-activity", "apple-contacts", "apple-health", "apple-mail",
              "apple-planner", "browser", "file-import", "local-folder"}
    profiles = {"calendar-exports", "contact-exports", "mail-exports", "note-exports",
                "table-exports", "task-feed", "transcript-exports"} | listed_profiles
    expected = {slug: None for slug in native} | {slug: "file-profile-v1" for slug in profiles}
    expected.update({slug: "python-worker-v1" for slug in [*cases, "weflow"]})
    actual = {row["id"]: row.get("runtime", {}).get("type") for row in rows}
    if expected != actual:
        raise AssertionError(f"Missing or stale collector tests: {expected.items() ^ actual.items()}")
    return cases


def stage(folder, slug, case):
    with ZipFile(build(ROOT, folder, slug)) as package:
        manifest = json.loads(package.read("connector.json"))
        files = manifest["runtime"]["files"]
        if sorted(package.namelist()) != sorted(["connector.json", *files]):
            raise AssertionError("Unexpected ZIP contents")
        for name, digest in files.items():
            data = package.read(name)
            target = folder / Path(name).name
            if target.exists() or hashlib.sha256(data).hexdigest() != digest:
                raise AssertionError("Duplicate or modified module")
            target.write_bytes(data)
    permissions = {"local-client"}
    if case.keys() & {"file", "directory", "repositories"}:
        permissions.add("selected-files")
    elif "cli" not in case or not (folder / "local_scope.py").exists():
        permissions.add("network")
    if set(manifest["permissions"]) != permissions or manifest["collection"] != ["scheduled"]:
        raise AssertionError("Fixture does not match declared permission or schedule")
    if not (folder / "collect.py").is_file():
        raise AssertionError("No snapshot entry point")
    return manifest


def collect(folder, slug, case, attempt):
    output = folder / attempt
    output.mkdir()
    job = dict(case["job"], id=slug, output=str(output))
    denied = attempt == "denied"
    calls = []
    repositories = []
    if "repositories" in case:
        repositories = [str(folder / name) for name in case["repositories"]]
        if denied:
            # A missing second repository must not publish even the readable first one.
            Path(repositories[-1]).rename(folder / "moved")
        job["repositories"] = json.dumps(repositories)
    elif "directory" in case:
        name = case.get("directoryName", "selected")
        if not name or name in (".", "..") or Path(name).name != name:
            raise AssertionError("Expected a single fixture directory name")
        root = folder / name
        if denied:
            root.rename(folder / "moved")
        elif attempt == "first":
            for relative, contents in case["directory"].items():
                path = root / relative
                if not path.resolve().is_relative_to(root):
                    raise AssertionError("Invalid fixture path")
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes(contents)
        job.update(input=str(root))
    elif "file" in case:
        name, contents = case["file"]
        path = folder / name
        if denied:
            path.unlink()
        else:
            path.write_bytes(contents)
        job.update(input=str(path), account="fixture")
    elif "cli" in case:
        calls = [("", command, reply) for command, reply in case["cli"]]
    else:
        calls = case["replies"]
        if "refreshToken" not in job:
            job.setdefault("token", "pos-test-token-928531")
    payload = json.dumps(job).encode()
    if len(payload) > 12288 or not all(isinstance(value, str) for value in job.values()):
        raise AssertionError("Invalid host payload")
    config = folder / "wire.json"
    config.write_text(json.dumps(dict(requests=calls[:1] if denied else calls, deny=denied,
                                      repositories=repositories)))
    result = subprocess.run([sys.executable, "-IB", HERE / "worker_transport.py", folder / "collect.py", config],
                            cwd=output, input=payload, capture_output=True, timeout=12,
                            env={"HOME": str(folder), "PATH": "", "LANG": "en_US.UTF-8"})
    if result.returncode != (1 if denied else 0):
        raise AssertionError(f"{attempt} exited {result.returncode} (77 means unexpected wire requests)")
    feeds = sorted(output.glob("*.posfeed"))
    secrets = [job[k].encode() for k in ("token", "key", "clientSecret", "refreshToken") if job.get(k)]
    if any(key in result.stderr + result.stdout for key in secrets):
        raise AssertionError("Credentials in diagnostics")
    rotation = None if not calls else calls[0][2]
    token = rotation.get("refresh_token") if isinstance(rotation, dict) else None
    if token and not denied:
        if len(result.stdout) > 8192 or result.stdout.count(b"\n") != 1 or json.loads(result.stdout) != {"refreshToken": token}:
            raise AssertionError("Invalid private renewal response")
        secrets.append(token.encode())
    elif result.stdout:
        raise AssertionError("Unexpected worker output")
    if denied:
        if feeds:
            raise AssertionError("Published after denial or missing input")
        return []
    rows = []
    for feed in feeds:
        if feed.is_symlink() or feed.name.startswith(".") or feed.stat().st_nlink != 1:
            raise AssertionError("Invalid feed file")
        data = feed.read_bytes()
        if any(key in data for key in secrets):
            raise AssertionError("Credential in saved data")
        rows.extend(batch(data)[0])
    if repositories:
        data = json.dumps(rows)
        forbidden = ("Other contributor", "Private fixture contents", "note.txt", job["account"], str(folder))
        if len(rows) != len(repositories) or any(value in data for value in forbidden):
            raise AssertionError("Git collection exceeded the authorized metadata or author scope")
    markers = case["expected"]
    markers = [markers] if isinstance(markers, str) else markers
    if not rows or not markers or not all(marker and any(marker in row["title"] or marker in row["text"]
                                                        for row in rows) for marker in markers):
        raise AssertionError("Missing expected content")
    if len({(row["source"], row["account"], row["id"]) for row in rows}) != len(rows):
        raise AssertionError("Repeated identity across output files")
    return rows


def exercise(slug, case, save):
    with tempfile.TemporaryDirectory() as root:
        folder = Path(root).resolve()
        manifest = stage(folder, slug, case)
        if "repositories" in case:
            git_repositories(folder, case["repositories"])
        rows = collect(folder, slug, case, "first")
        undeclared = {row["source"] for row in rows} - set(manifest["sources"])
        if undeclared:
            raise AssertionError(f"Undeclared output sources: {undeclared}")
        if rows != collect(folder, slug, case, "replay"):
            raise AssertionError("Unstable output for identical input")
        collect(folder, slug, case, "denied")
        if save:
            destination = save / slug
            destination.mkdir()
            for feed in (folder / "first").glob("*.posfeed"):
                shutil.copyfile(feed, destination / feed.name)
        return len(rows)


def verify(test, save=None, *, cases=None):
    if cases is None:
        cases = inventory()
    total = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        runs = {slug: pool.submit(exercise, slug, case, save) for slug, case in sorted(cases.items())}
        for slug, run in runs.items():
            rerun = f"python3.11 -IB tests/test_worker_contract.py --only {catalog.validate_slug(slug)}"
            with test.subTest(package=slug, rerun=rerun):
                total += run.result()
    return len(cases), total


class SnapshotContract(unittest.TestCase):
    def test_every_package(self):
        verify(self)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", metavar="ID", help="Exercise one scheduled worker, e.g. gmail")
    parser.add_argument("--feeds", type=Path, help="Save synthetic feeds in a new directory")
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        parser.error("Use Python 3.11 or newer with SQLite serialization support.")
    try:
        cases = inventory(args.only)
        if args.feeds:
            if not args.only:
                # The host imports the feeds corresponding to its current catalog.
                for slug in catalog.unlisted_for(ROOT):
                    cases.pop(slug, None)
            args.feeds.mkdir()
    except (FileExistsError, ValueError) as error:
        parser.error(str(error))
    packages, rows = verify(unittest.TestCase(), args.feeds, cases=cases)
    summary = f"{args.only} snapshot ZIP" if args.only else f"{packages} snapshot ZIPs"
    unit = "record" if rows == 1 else "records"
    print(f"PASS {summary}, {rows} synthetic {unit}, stable replay and denied access")
