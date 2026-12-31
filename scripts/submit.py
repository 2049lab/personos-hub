"""Prepare pinned collector releases for review, without executing upstream code."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import catalog
import community_docs
import mirror
import review_changes
import upstream

ROOT = Path(__file__).resolve().parents[1]
HOMES = ("README.md", "README.zh-CN.md")
ORIGIN_FIELDS = ("publisher", "repository", "directory")


def git(root, *args, env=None):
    return subprocess.run(["git", *args], cwd=root, env=env, check=True, capture_output=True,
                          stdin=subprocess.DEVNULL, timeout=45).stdout


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def parse_request(event):
    """Read only the fixed fields from a GitHub Issue Form. No shell interpolation."""
    issue = event["issue"]
    if not issue["title"].startswith("[Publish]"):
        raise ValueError("Expected a publication request")
    body = issue["body"].replace("\r\n", "\n")
    fields = re.split(r"^### (.+)$", body, flags=re.M)
    labels = ("Repository", "Collector ID", "Release", "Directory", "Verification")
    # Editing or reopening an older issue reruns the workflow with its original headings.
    legacy = ("Repository / 仓库", "Collector ID / 采集器 ID", "Release / 发布版本",
              "Directory / 子目录", "Verification / 采集验证")
    if tuple(fields[1::2]) not in (labels, legacy):
        raise ValueError("Submit the original publication form with all fields")
    repository, slug, ref, directory, evidence = (s.strip() for s in fields[2::2])
    if directory in {"_No response_", "."}:
        directory = ""
    if not evidence or evidence == "_No response_":
        raise ValueError("Provide reproducible results using fictional data")
    catalog.validate_slug(slug)
    catalog.validate_origin(repository, directory, "0" * 40)
    if not ref or len(ref) > 255 or any(c.isspace() for c in ref):
        raise ValueError("Expected a release tag, commit or latest")
    return dict(slug=slug, repository=repository, directory=directory, ref=ref)


def load_index(root):
    raw = catalog.catalog(root)
    if (root / "index.json").read_bytes() != raw:
        raise ValueError("Rebuild the catalog before preparing a release")
    return json.loads(raw)


def build(slug, repository, directory, ref):
    catalog.validate_slug(slug)
    catalog.validate_origin(repository, directory, "0" * 40)
    revision = upstream.resolve(repository, ref)
    upstream.verify_publication(repository, revision)
    return mirror.build(upstream.reader(repository, revision), slug, repository, directory, revision)


def changed_listings(root, base, index):
    previous = json.loads(review_changes.base_index(root, base)).get("listings", {})
    for slug, listing in sorted(index.get("listings", {}).items()):
        if previous.get(slug) != listing:
            yield slug, listing
        else:
            delta = git(root, "diff", "--no-ext-diff", "--no-textconv", "--name-only", base,
                        "--", f"connectors/{slug}")
            if delta:
                raise ValueError(f"Change {slug} at its upstream repository and submit a new release")


def verify(root, base):
    """Rebuild each changed listing directly from its upstream, including its README and tests."""
    index = load_index(root)
    if not review_changes.check(root, base):
        raise ValueError("Catalog review failed")
    count = 0
    for slug, listing in changed_listings(root, base, index):
        expected, files = build(slug, listing["repository"], listing["directory"], listing["revision"])
        mirror.verify(root, slug, expected, files)
        count += 1
    print(f"Reproduced {count} community releases from their upstream commits")


def replace_entries(root, stage, paths):
    """Install a validated set of paths. Restore the previous tree on write failure."""
    backups = stage / ".previous"
    saved, added = [], []
    try:
        for path in paths:
            old, new, backup = root / path, stage / path, backups / path
            if old.exists():
                backup.parent.mkdir(parents=True, exist_ok=True)
                old.rename(backup)
                saved.append((backup, old))
            if new.exists():
                old.parent.mkdir(parents=True, exist_ok=True)
                new.rename(old)
                added.append(old)
    except BaseException:
        for path in reversed(added):
            path.rename(stage / path.relative_to(root))
        for backup, old in reversed(saved):
            backup.rename(old)
        raise


class AlreadyListed(Exception):
    """A repository-wide release did not update this collector."""


def check_clean(root, paths):
    for path in paths:
        dest = root / path
        if dest.resolve() != dest:
            raise ValueError("Refusing to replace linked paths")
    if git(root, "status", "--porcelain", "--untracked-files=all", "--ignored", "--", *paths):
        raise ValueError("Save local changes to the affected files before preparing this release")


def approval_url(issue):
    if type(issue) is not int or issue < 1:
        raise ValueError("A transfer needs the issue documenting both parties' approval")
    return f"https://github.com/2049lab/personos-hub/issues/{issue}"


@contextmanager
def stage_change(root, slug, repository=None, directory=None, ref="latest", transfer=None, retire=False, scanning=False):
    """Generate a complete proposal in a disposable directory inside the working tree."""
    catalog.validate_slug(slug)
    package = f"connectors/{slug}"
    registration = f"listings/{slug}.json"
    tombstone = f"retired/{slug}.json"
    paths = [package, registration, *HOMES, "index.json"]
    index = load_index(root)
    old = index.get("listings", {}).get(slug)
    if (root / tombstone).exists():
        raise ValueError("Retired IDs are reserved. Choose a new ID")
    if old is None and (root / package).exists():
        raise ValueError("ID is already reserved for a Hub package")
    if retire and not old:
        raise ValueError("Only an existing community package can be retired")
    if retire:
        paths.append(tombstone)
    else:
        repository = repository or (old or {}).get("repository")
        directory = (old or {}).get("directory", "") if directory is None else directory
        listing, files = build(slug, repository, directory, ref)
        changed = bool(old and any(old[k] != listing[k] for k in ORIGIN_FIELDS))
        if changed:
            approval = approval_url(transfer)
            handoff = f"transfers/{slug}/{listing['revision']}.json"
            paths.append(handoff)
        elif transfer is not None:
            raise ValueError("No change of upstream to approve")
        if scanning and old:
            if review_changes.version(listing) < review_changes.version(old):
                raise AlreadyListed
            if listing["digest"] == old["digest"] and all(
                (root / name).read_bytes() == data for name, data in files.items()
                if not name.endswith(("/README.md", "/UPSTREAM.txt"))
            ):
                raise AlreadyListed
        if old and (listing["revision"] == old["revision"] or
                    review_changes.version(listing) <= review_changes.version(old)):
            raise ValueError("An update needs a new revision and a higher collector version")
    check_clean(root, paths)
    with tempfile.TemporaryDirectory(prefix=".publish-", dir=root) as folder:
        stage = Path(folder)
        for name in ("connectors", "listings", "shared"):
            if (root / name).exists():
                shutil.copytree(root / name, stage / name, symlinks=True)
        for name in HOMES:
            shutil.copyfile(root / name, stage / name)
        if old:
            shutil.rmtree(stage / package)
            (stage / registration).unlink()
        if retire:
            write_json(stage / tombstone, old)
        else:
            if changed:
                write_json(stage / handoff, {"from": old, "to": listing, "approval": approval})
            for relative, data in files.items():
                dest = stage / relative
                if dest.resolve() != dest or stage / package not in dest.parents:
                    raise ValueError("Unexpected path in mirror")
                dest.parent.mkdir(parents=True, exist_ok=True)
                with dest.open("xb") as stream:
                    stream.write(data)
            write_json(stage / registration, listing)
            mirror.verify(stage, slug, listing, files)
        raw = catalog.catalog(stage, source=root)
        if len(raw) > 2 ** 20 or len(catalog.collectors(json.loads(raw))) > 512:
            raise ValueError("Catalog exceeds current Mac limits")
        (stage / "index.json").write_bytes(raw)
        community_docs.render(stage)
        previous = review_changes.collectors((root / "index.json").read_bytes())
        if not review_changes.review(previous, review_changes.collectors(raw)):
            raise ValueError("Version or disclosure check failed")
        if not retire:
            print(f"{slug} {listing['version']}  {repository}  {listing['revision']}")
        yield stage, paths


def save_patch(root, stage, paths, destination):
    """Use a temporary Git index to create a new, reviewable patch without touching the checkout."""
    env = {**os.environ, "GIT_INDEX_FILE": str(stage / ".patch-index"),
           "GIT_DIR": git(root, "rev-parse", "--absolute-git-dir").decode().strip(),
           "GIT_WORK_TREE": str(stage)}
    git(stage, "read-tree", "HEAD", env=env)
    git(stage, "add", "--all", "--force", "--", *paths, env=env)
    diff = git(stage, "diff", "--cached", "--no-ext-diff", "--no-textconv", "--binary", "HEAD", "--", *paths, env=env)
    if not diff:
        raise ValueError("No changes to propose")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("xb") as stream:
        stream.write(diff)


def prepare(root, *, patch=None, **options):
    with stage_change(root, **options) as (stage, paths):
        check_clean(root, paths)
        if patch is None:
            replace_entries(root, stage, paths)
        else:
            save_patch(root, stage, paths, patch)


def updates(root, output):
    failed = 0
    proposed = 0
    for slug, item in sorted(load_index(root).get("listings", {}).items()):
        try:
            try:
                tag = upstream.latest(item["repository"])
            except FileNotFoundError:
                print(f"{slug}  no stable release")
                continue
            revision = upstream.resolve(item["repository"], tag)
            if revision == item["revision"]:
                continue
            prepare(root, patch=output / f"{slug}.patch", slug=slug, ref=revision, scanning=True)
            proposed += 1
        except AlreadyListed:
            print(f"{slug}  package unchanged")
        except (ValueError, OSError, subprocess.SubprocessError):
            failed += 1
            print(f"{slug}  review needed, reproduce with submit.py prepare {slug}")
    print(f"Prepared {proposed} update proposals, {failed} need attention")
    if failed:
        raise ValueError("Some releases need manual review")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    commands = parser.add_subparsers(dest="command", required=True)
    submit = commands.add_parser("prepare", help="Prepare a first release or an update")
    submit.add_argument("slug")
    submit.add_argument("--repository")
    submit.add_argument("--directory")
    submit.add_argument("--ref", default="latest")
    submit.add_argument("--transfer", type=int, metavar="ISSUE")
    submit.add_argument("--patch", type=Path)
    remove = commands.add_parser("retire")
    remove.add_argument("slug")
    remove.add_argument("--patch", type=Path)
    event = commands.add_parser("issue")
    event.add_argument("event", type=Path)
    event.add_argument("--output", required=True, type=Path)
    scan = commands.add_parser("updates")
    scan.add_argument("--output", required=True, type=Path)
    check = commands.add_parser("verify")
    check.add_argument("--base", required=True)
    args = vars(parser.parse_args())
    root = args.pop("root").resolve()
    command = args.pop("command")
    if command == "verify":
        verify(root, args["base"])
    elif command == "updates":
        updates(root, args["output"])
    elif command == "issue":
        request = parse_request(json.loads(args["event"].read_bytes()))
        prepare(root, patch=args["output"] / (request["slug"] + ".patch"), **request)
    else:
        prepare(root, retire=command == "retire", **args)


if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError:
        sys.exit("Missing release, file or directory. Check the upstream tag and required publication files.")
    except (OSError, KeyError, TypeError, AttributeError, subprocess.SubprocessError):
        sys.exit("Could not prepare the submission. Check the publication form, repository and checkout.")
    except ValueError as error:
        # Do not relay arbitrary upstream strings to the Actions command parser.
        message = str(error).replace("::", ": :").splitlines()
        sys.exit("Publication failed. " + (message[0][:180] if message else "Check the package."))
