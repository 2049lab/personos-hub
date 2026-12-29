"""Build a clean, reproducible collection of installable packages from a verified catalog."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from catalog import catalog, collectors
from package import build


def bundle(root: Path, output: Path) -> int:
    expected = catalog(root)
    if expected != (root / "index.json").read_bytes():
        raise ValueError("Stale catalog. Regenerate index.json before packaging.")
    if output.exists() or output.is_symlink():
        raise ValueError("Choose a new output directory.")
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = [row for row in collectors(json.loads(expected)) if "runtime" in row]
    if not rows:
        raise ValueError("This catalog has no installable packages.")
    with tempfile.TemporaryDirectory(dir=output.parent) as scratch:
        stage = Path(scratch) / "packages"
        checksums = []
        for row in rows:
            archive = build(root, stage, row["id"])
            with ZipFile(archive) as package:
                if package.testzip() or json.loads(package.read("connector.json")) != {
                    k: v for k, v in row.items() if k != "manifest"
                }:
                    raise ValueError(f"Unexpected archive contents for {row['id']}")
            checksums.append(f"{hashlib.sha256(archive.read_bytes()).hexdigest()}  {archive.name}\n")
        (stage / "SHA256SUMS").write_text("".join(checksums), encoding="utf-8")
        stage.rename(output)
    return len(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(f"Verified and packaged {bundle(args.root, args.output)} collectors")
    except (OSError, ValueError) as error:
        sys.exit(str(error))
