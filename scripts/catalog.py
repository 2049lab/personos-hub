"""Validate a Hub or rebuild its deterministic source catalog. See docs/format.md."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

FIELDS = {"kind", "collection", "format", "id", "name", "version", "platforms", "capabilities", "permissions", "sources"}
VOCAB = {
    "platforms": {"macos", "ios"},
    "collection": {"triggered", "scheduled", "continuous"},
    "permissions": {"selected-files", "session-files", "local-client", "local-bridge",
                    "network", "healthkit", "browser-page", "approved-excerpts"},
}


CAPABILITIES = {
    "collector": {"import", "sync", "clip"},
    "access": {"notify", "request-read"},
    "adapter": set(),
}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate field {key!r}")
        result[key] = value
    return result


def manifest(path: Path) -> dict:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 65536:
        raise ValueError(f"Expected a regular connector.json up to 64 KiB in {path.parent}")
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    if not isinstance(data, dict) or set(data) != FIELDS:
        raise ValueError("Expected exactly the v1 fields in docs/format.md")
    if type(data["format"]) is not int or data["format"] != 1:
        raise ValueError("Unsupported format")
    if data["id"] != path.parent.name or not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", data["id"]):
        raise ValueError("Invalid id or directory mismatch")
    name = data["name"]
    if not isinstance(name, str) or not name.strip() or name.strip() != name or not name.isprintable():
        raise ValueError("Invalid name")
    if not isinstance(data["version"], str) or not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", data["version"]):
        raise ValueError("Expected a numeric major.minor.patch version")
    kind = data["kind"]
    if not isinstance(kind, str) or kind not in CAPABILITIES:
        raise ValueError("Unknown package kind")
    for field in (*VOCAB, "sources", "capabilities"):
        values = data[field]
        if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
            raise ValueError(f"{field} must be a string list")
        if field == "collection" and bool(values) != (kind == "collector"):
            raise ValueError("Only collectors declare collection modes and at least one is required")
        if not values and field != "collection" and not (kind == "adapter" and field == "capabilities"):
            raise ValueError(f"Empty {field}")
        if len(set(values)) != len(values):
            raise ValueError(f"Duplicate {field}")
        if field in VOCAB and not set(values) <= VOCAB[field]:
            raise ValueError(f"Unknown {field}")
    if not set(data["capabilities"]) <= CAPABILITIES[kind]:
        raise ValueError(f"Invalid capabilities for {kind}")
    if any(not re.fullmatch("[a-z0-9][a-z0-9_-]*", v) for v in data["sources"]):
        raise ValueError("Invalid source")
    if ("request-read" in data["capabilities"]) != ("approved-excerpts" in data["permissions"]):
        raise ValueError("request-read and approved-excerpts must occur together")
    return data


def catalog(root: Path) -> bytes:
    packages = root / "connectors"
    if packages.is_symlink() or not packages.is_dir():
        raise ValueError("Missing connectors directory or unexpected symlink")
    rows = []
    for directory in sorted(packages.iterdir()):
        if directory.is_symlink():
            raise ValueError(f"Unexpected link {directory}")
        if not directory.is_dir():
            continue
        path = directory / "connector.json"
        try:
            row = manifest(path)
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from exc
        rows.append(dict(row, manifest=path.relative_to(root).as_posix()))
    if not rows:
        raise ValueError("No connectors found")
    # Keep assistive clients and compatibility adapters out of the collector listing.
    index = {"format": 1, "connectors": [row for row in rows if row["kind"] == "collector"],
             "support": [row for row in rows if row["kind"] != "collector"]}
    return (json.dumps(index, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--require", nargs="+", default=[], metavar="ID",
                        help="require source packages selected by the host")
    parser.add_argument("--write", action="store_true", help="regenerate index.json")
    args = parser.parse_args()
    path = args.root / "index.json"
    try:
        expected = catalog(args.root)
        index = json.loads(expected)
        rows = index["connectors"] + index["support"]
        missing = set(args.require) - {row["id"] for row in rows}
        if missing:
            raise ValueError("Missing required packages: " + ", ".join(sorted(missing)))
        if path.is_symlink():
            raise ValueError("Refusing a symlinked index")
        if args.write:
            path.write_bytes(expected)
        elif not path.is_file() or expected != path.read_bytes():
            raise ValueError("Stale or missing index.json. Run scripts/catalog.py --write.")
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
    print(f"Verified {len(rows)} source packages")


if __name__ == "__main__":
    main()
