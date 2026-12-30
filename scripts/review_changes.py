"""Compare the working Hub with a local base commit before accepting a collector change."""
from __future__ import annotations

import argparse
from collections.abc import Iterator
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import subprocess
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import catalog


def git(root: Path, *args: str, data: bytes = b"") -> bytes:
    # Read only local objects, including in partial clones.
    return subprocess.run(
        ["git", "--no-pager", "--no-replace-objects", *args],
        cwd=root, env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": ""},
        capture_output=True, input=data, check=True, timeout=15,
    ).stdout


def base_index(root: Path, sha: str) -> bytes:
    if not re.fullmatch(r"[0-9a-fA-F]{40}(?:[0-9a-fA-F]{24})?", sha):
        raise ValueError("Expected a full commit SHA")
    return git(root, "show", "--no-ext-diff", "--no-textconv", f"{sha}^{{commit}}:index.json")


@dataclass
class Inventory:
    rows: dict[str, dict]
    listings: dict[str, dict]
    support: set[str]


def inventory(data: bytes) -> Inventory:
    index = json.loads(data, object_pairs_hook=catalog.unique_object)
    if not isinstance(index, dict) or type(index.get("format")) is not int or index["format"] != 1:
        raise ValueError("Invalid index")
    previews = index.get("disclosures", {})
    listings = index.get("listings", {})
    if not isinstance(previews, dict) or not isinstance(listings, dict):
        raise ValueError("Invalid disclosures or listings")
    result = {}
    for row in catalog.collectors(index):
        # Validate both revisions before printing any IDs, versions or permission names.
        if row["id"] in listings:
            catalog.validate_listing(listings[row["id"]], row)
        row.pop("manifest", None)
        catalog.validate(row)
        if row["kind"] != "collector":
            raise ValueError("Invalid collector")
        slug = row["id"]
        if slug in previews:
            row["disclosure"] = catalog.validate_disclosure(previews[slug])
        result[slug] = row
    support = {catalog.validate_slug(row["id"]) for row in index.get("support", [])}
    if result.keys() & support or not listings.keys() <= (result.keys() & previews.keys()):
        raise ValueError("Invalid or ambiguous collector identity")
    return Inventory(result, listings, support)


def collectors(data: bytes) -> dict[str, dict]:
    return inventory(data).rows


def version(row: dict) -> tuple[int, ...]:
    return tuple(map(int, row["version"].split(".")))


def review(before: dict[str, dict], after: dict[str, dict]) -> bool:
    added = after.keys() - before.keys()
    removed = before.keys() - after.keys()
    updated = {key for key in before.keys() & after.keys() if before[key] != after[key]}
    print(f"Collectors: {len(added)} added, {len(updated)} updated, {len(removed)} removed")
    errors = []
    for slug in sorted(added):
        row = after[slug]
        print(f"ADDED {slug} {row['version']}  permissions {', '.join(sorted(row['permissions']))}")
        if "disclosure" not in row:
            errors.append(f"{slug} needs disclosure.json")
    for slug in sorted(updated):
        old, new = before[slug], after[slug]
        fields = sorted(k for k in old.keys() | new.keys() if k != "version" and old.get(k) != new.get(k))
        details = ", ".join(fields) or "version only"
        print(f"UPDATED {slug} {old['version']} -> {new['version']}  {details}")
        previous, current = set(old["permissions"]), set(new["permissions"])
        if previous != current:
            changes = ["+" + p for p in sorted(current - previous)] + ["-" + p for p in sorted(previous - current)]
            print("  Permissions " + " ".join(changes))
        installable = "runtime" in old or "runtime" in new
        behavior = set(fields) - {"name", "disclosure"}
        if version(new) < version(old):
            errors.append(f"{slug} cannot downgrade")
        elif installable and behavior and new["version"] == old["version"]:
            errors.append(f"{slug} must increase version after a behavior change")
        if "disclosure" in old and "disclosure" not in new:
            errors.append(f"{slug} needs disclosure.json")
    for slug in sorted(removed):
        print(f"REMOVED {slug} {before[slug]['version']}  review removal or ID change")
    for message in errors:
        print("ERROR " + message)
    return not errors


class ReviewError(ValueError):
    """A review finding whose message contains only validated identifiers."""


def record_paths(root: Path, folder: str) -> Iterator[str]:
    directory = root / folder
    if directory.is_symlink():
        raise ReviewError("Ownership history cannot contain links")
    if not directory.exists():
        return
    for path in sorted(directory.iterdir()):
        if path.is_symlink():
            raise ReviewError("Ownership history cannot contain links")
        if folder == "transfers":
            catalog.validate_slug(path.name)
            if not path.is_dir():
                raise ReviewError("Expected a directory for each transferred ID")
            yield from record_paths(root, f"transfers/{path.name}")
            continue
        info = path.stat()
        if (not path.is_file() or path.suffix != ".json" or info.st_nlink != 1
                or info.st_size > 4096 or info.st_mode & 0o111):
            raise ReviewError("Expected regular ownership records up to 4 KiB")
        if folder == "retired":
            catalog.validate_slug(path.stem)
        elif not re.fullmatch("[0-9a-f]{40}", path.stem):
            raise ReviewError("Transfer filenames must identify the new commit")
        yield path.relative_to(root).as_posix()


def history(root: Path, sha: str) -> tuple[set[str], dict[str, dict]]:
    """Old records are byte-for-byte immutable. Only new records need semantic comparison."""
    paths = set(record_paths(root, "retired")) | set(record_paths(root, "transfers"))
    tree = git(root, "ls-tree", "-rz", sha, "--", "retired", "transfers")
    original = {}
    for entry in tree.split(b"\0")[:-1]:
        meta, name = entry.split(b"\t", 1)
        mode, kind, oid = meta.split()
        label = name.decode()
        if mode != b"100644" or kind != b"blob" or label not in paths:
            raise ReviewError("Ownership history is immutable")
        original[label] = oid
    if original:
        # Use Git's object format and ignore checkout filters. Paths are validated above.
        data = "".join(name + "\n" for name in original).encode()
        hashes = git(root, "hash-object", "--no-filters", "--stdin-paths", data=data)
        if hashes.splitlines() != list(original.values()):
            raise ReviewError("Ownership history is immutable")
    retired = {Path(name).stem for name in original if name.startswith("retired/")}
    additions = {name: json.loads((root / name).read_bytes(), object_pairs_hook=catalog.unique_object)
                 for name in paths - original.keys()}
    return retired, additions


def transfer(slug: str, old: dict, new: dict, records: dict[str, dict]) -> None:
    path = f"transfers/{slug}/{new['revision']}.json"
    evidence = records.pop(path, None)
    url = evidence.get("approval") if isinstance(evidence, dict) else None
    if (not isinstance(url, str)
            or not re.fullmatch(r"https://github[.]com/2049lab/personos-hub/issues/[1-9][0-9]*", url)
            or evidence != {"from": old, "to": new, "approval": url}):
        raise ReviewError(f"Record the approved transfer in {path}")
    print(f"TRANSFER {slug} {old['publisher']} -> {new['publisher']}  verify both approvals at {url}")
    print(f"  Previous upstream {old['repository']}  directory {old['directory'] or '.'}")


def ownership(root: Path, sha: str, before: Inventory, after: Inventory) -> None:
    retired, records = history(root, sha)
    occupied = after.rows.keys() | after.support
    if retired & occupied:
        raise ReviewError("Retired IDs are reserved")
    for slug in sorted(before.listings.keys() | after.listings.keys()):
        old = before.listings.get(slug)
        new = after.listings.get(slug)
        if old == new:
            if before.rows[slug] != after.rows[slug]:
                raise ReviewError(f"Change {slug} at its upstream repository and submit a new release")
            continue
        if new is None:
            if slug in occupied:
                raise ReviewError(f"{slug} cannot become an official or support package")
            marker = f"retired/{slug}.json"
            if records.pop(marker, None) != old:
                raise ReviewError(f"Store the last approved listing in {marker}")
            print(f"RETIRED {slug} {old['publisher']}  ID reserved")
            continue
        if old is None:
            if slug in before.rows or slug in before.support:
                raise ReviewError(f"{slug} is already an official or support package")
        else:
            if version(new) <= version(old) or new["revision"] == old["revision"]:
                raise ReviewError(f"{slug} needs a higher version and a new revision")
            if any(old[k] != new[k] for k in ("publisher", "repository", "directory")):
                transfer(slug, old, new, records)
        print(f"PUBLISHER {slug} {new['publisher']}  {new['repository']}  "
              f"directory {new['directory'] or '.'}  {new['revision']}")
    if records:
        raise ReviewError("Unrelated ownership records are not accepted")


def check(root: Path, sha: str) -> bool:
    # Raw validation and Git errors can contain arbitrary contributor-controlled text.
    try:
        before = inventory(base_index(root, sha))
    except (OSError, subprocess.SubprocessError, KeyError, ValueError, TypeError, AttributeError, RecursionError):
        print("ERROR Cannot read the base catalog. Check the full commit SHA and checkout depth.")
        return False
    try:
        after = inventory(catalog.catalog(root))
        valid = review(before.rows, after.rows)
        ownership(root, sha, before, after)
        return valid
    except ReviewError as exc:
        print(f"ERROR {exc}")
    except (OSError, subprocess.SubprocessError, KeyError, ValueError, TypeError, AttributeError, RuntimeError):
        print("ERROR Invalid current catalog or ownership history. Check sources, digests and records.")
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--base", required=True, metavar="SHA", help="Full SHA of the local PR base commit")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Hub checkout (default: working directory)")
    args = parser.parse_args()
    return 0 if check(args.root, args.base) else 1


if __name__ == "__main__":
    sys.exit(main())
