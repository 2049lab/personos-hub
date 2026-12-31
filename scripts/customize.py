"""Package a reviewed collector with a local record policy. See docs/customize.md."""
from __future__ import annotations

import argparse
import ast
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import catalog
import connector


def policy_source(path):
    data = connector.read(path, 2**20)
    try:
        tree = ast.parse(data, "record_policy.py")
        compile(tree, "record_policy.py", "exec")
    except (SyntaxError, ValueError):
        raise ValueError("Invalid Python policy.") from None
    if not any(isinstance(node, ast.FunctionDef) and node.name == "transform" for node in tree.body):
        raise ValueError("Define transform(record) in the policy file.")
    return data


def customize(root: Path, slug: str, policy: Path, output: Path, version: str | None = None) -> Path:
    root = root.resolve()
    manifest = root / "connectors" / slug / "connector.json"
    if not slug or slug in (".", "..") or Path(slug).name != slug or manifest.resolve() != manifest:
        raise ValueError("Expected a package ID and a regular package directory.")
    if slug in catalog.unlisted_for(root):
        raise ValueError("The collector is no longer published by this Hub.")
    row = catalog.manifest(manifest)
    files = catalog.payload(root, row)
    names = {Path(path).name: path for path in files}
    if row.get("runtime", {}).get("type") != "python-worker-v1" or "collect.py" not in names:
        raise ValueError("Select a scheduled Python collector with a collect.py entry point.")
    if names.keys() & {"base_collect.py", "record_policy.py", "policy_feed.py"}:
        raise ValueError("Choose an original package without policy helper names.")

    old = tuple(map(int, row["version"].split(".")))
    row["version"] = version if version is not None else f"{old[0]}.{old[1]}.{old[2] + 1}"
    entry = Path(names["collect.py"])
    # Keep the entry at its original path so hosts can recognize paired scope modules.
    files[entry.with_name("base_collect.py").as_posix()] = files[entry.as_posix()]
    files[entry.as_posix()] = connector.read(ROOT / "shared/policies/collect.py")
    files[f"connectors/{slug}/record_policy.py"] = policy_source(policy)
    validator = connector.read(ROOT / "shared/snapshots/publish.py")
    if files.get(names.get("publish.py")) != validator:
        files["shared/policies/policy_feed.py"] = validator
    row["runtime"]["files"] = {path: sha256(data).hexdigest() for path, data in files.items()}
    catalog.validate(row)
    if tuple(map(int, row["version"].split("."))) <= old:
        raise ValueError("Use a version higher than the original package.")

    with TemporaryDirectory() as temp:
        staging = Path(temp).resolve()
        for relative, data in files.items():
            target = staging / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        (staging / "connectors" / slug / "connector.json").write_bytes(connector.encode(row))
        connector.safe_path(output).mkdir(parents=True, exist_ok=True)
        return connector.pack(staging, slug, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("slug", metavar="ID")
    parser.add_argument("--policy", type=Path, required=True, help="Python file defining transform(record)")
    parser.add_argument("--output", type=Path, required=True, help="Destination directory for the local ZIP")
    parser.add_argument("--root", type=Path, default=ROOT, help="Source Hub checkout")
    parser.add_argument("--version", help="New package version, defaults to the next patch")
    args = parser.parse_args()
    try:
        print(customize(args.root, args.slug, args.policy, args.output, args.version))
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
