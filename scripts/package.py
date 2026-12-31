"""Build a single-collector ZIP for local installation. Runs no package code."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
from catalog import manifest, payload, unlisted_for


def build(root: Path, output: Path, slug: str) -> Path:
    if not slug or Path(slug).name != slug or slug in (".", ".."):
        raise ValueError("Expected a package ID")
    path = root.resolve() / "connectors" / slug / "connector.json"
    if path.resolve() != path:
        raise ValueError("Unexpected link")
    row = manifest(path)
    if "runtime" not in row:
        raise ValueError(f"{slug} is a source package only")
    files = payload(root, row)
    output.mkdir(parents=True, exist_ok=True)
    dest = output / f"{slug}-{row['version']}.zip"
    with ZipFile(dest, "w") as archive:
        archive.writestr(ZipInfo("connector.json"), json.dumps(row, sort_keys=True, ensure_ascii=False).encode())
        for relative, data in sorted(files.items()):
            archive.writestr(ZipInfo(relative), data)
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("ids", nargs="+")
    args = parser.parse_args()
    try:
        if unlisted_for(args.root).intersection(args.ids):
            raise ValueError("A requested collector is no longer published by this Hub.")
        for slug in args.ids:
            print(build(args.root, args.output, slug))
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
