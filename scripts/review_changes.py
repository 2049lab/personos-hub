"""Compare the working Hub with a local base commit before accepting a collector change."""
from __future__ import annotations

import argparse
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


def base_index(root: Path, sha: str) -> bytes:
    if not re.fullmatch(r"[0-9a-fA-F]{40}(?:[0-9a-fA-F]{24})?", sha):
        raise ValueError("Expected a full commit SHA")
    # Read a blob directly. A partial clone must already have the base index.
    return subprocess.run(
        ["git", "--no-pager", "--no-replace-objects", "show", "--no-ext-diff", "--no-textconv",
         f"{sha}^{{commit}}:index.json"],
        cwd=root, env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": ""},
        capture_output=True, stdin=subprocess.DEVNULL, check=True, timeout=15,
    ).stdout


def collectors(data: bytes) -> dict[str, dict]:
    index = json.loads(data, object_pairs_hook=catalog.unique_object)
    if not isinstance(index, dict) or type(index.get("format")) is not int or index["format"] != 1:
        raise ValueError("Invalid index")
    previews = index.get("disclosures", {})
    if not isinstance(previews, dict):
        raise ValueError("Invalid disclosures")
    result = {}
    for row in catalog.collectors(index):
        # Validate both revisions before printing any IDs, versions or permission names.
        row.pop("manifest", None)
        catalog.validate(row)
        if row["kind"] != "collector":
            raise ValueError("Invalid collector")
        slug = row["id"]
        if slug in previews:
            row["disclosure"] = catalog.validate_disclosure(previews[slug])
        result[slug] = row
    return result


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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--base", required=True, metavar="SHA", help="Full SHA of the local PR base commit")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Hub checkout (default: working directory)")
    args = parser.parse_args()
    # Raw validation and Git errors can contain arbitrary contributor-controlled text.
    try:
        before = collectors(base_index(args.root, args.base))
    except (OSError, subprocess.SubprocessError, KeyError, ValueError, TypeError, RecursionError):
        print("ERROR Cannot read the base catalog. Check the full commit SHA and checkout depth.")
        return 1
    try:
        after = collectors(catalog.catalog(args.root))
        return 0 if review(before, after) else 1
    except (OSError, KeyError, ValueError, TypeError, RuntimeError):
        # Path.resolve raises RuntimeError on symlink loops in Python 3.11.
        print("ERROR Invalid current catalog. Run scripts/catalog.py to check sources and digests.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
