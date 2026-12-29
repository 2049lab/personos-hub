"""Review unlisted candidates and rebuild the legacy resource catalog offline."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).absolute().parent
CATEGORIES = {
    "communication", "documents", "planning", "development", "creative", "data",
    "social", "marketing", "customers", "finance", "operations", "lifestyle",
}
PREVIEW = {"preview", "tool", "args"}
DIRECT = {"direct", "path", "scope", "oauthHost", "codeOnly", "hosted", "callbackPort", "consentName"}
FIELDS = {"slug", "name", "category"} | PREVIEW | DIRECT


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON field {key!r}")
        result[key] = value
    return result


def read_json(path: Path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 65536:
        raise ValueError(f"Expected a regular JSON file up to 64 KiB at {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    except ValueError as exc:
        raise ValueError(f"{path}: {exc}") from exc


def files(directory: Path, suffix: str):
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError(f"Expected a directory at {directory}")
    for path in sorted(directory.iterdir()):
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Unexpected link or non-file at {path}")
        if path.name == ".DS_Store":
            continue
        if path.suffix != suffix:
            raise ValueError(f"Unexpected file at {path}")
        yield path


def text(value) -> bool:
    return isinstance(value, str) and bool(value) and value.isprintable() and value == value.strip()


def valid_preview(row: dict) -> bool:
    return text(row.get("preview")) and text(row.get("tool")) and isinstance(row.get("args"), dict)


def validate(row: dict, path: Path) -> None:
    if not isinstance(row, dict) or row.get("slug") != path.stem or not re.fullmatch("[a-z][a-z0-9_]*", path.stem):
        raise ValueError(f"Invalid slug or file name mismatch at {path}")
    if (row.keys() - FIELDS or not text(row.get("name")) or
            not text(row.get("category")) or row["category"] not in CATEGORIES):
        raise ValueError(f"Unknown fields, invalid name or category at {path}")
    if PREVIEW & row.keys() and not valid_preview(row):
        raise ValueError(f"Expected preview, tool and args together at {path}")
    if "hosted" in row:
        hosted = row["hosted"]
        if not isinstance(hosted, dict) or hosted.keys() != PREVIEW or not valid_preview(hosted):
            raise ValueError(f"Invalid hosted preview at {path}")
    if DIRECT & row.keys():
        if not text(row.get("direct")) or not text(row.get("path")) or not row["path"].startswith("/"):
            raise ValueError(f"Expected a direct host and path at {path}")
        for key in {"oauthHost", "consentName", "scope"} & row.keys():
            if not text(row[key]):
                raise ValueError(f"Invalid {key} at {path}")
        if "codeOnly" in row and type(row["codeOnly"]) is not bool:
            raise ValueError(f"Invalid codeOnly at {path}")
        if "callbackPort" in row and (type(row["callbackPort"]) is not int or not 1 <= row["callbackPort"] <= 65535):
            raise ValueError(f"Invalid callbackPort at {path}")
    fixture = path.parent.name == "fixtures"
    if row["slug"] == "sayver" and (not fixture or row.get("direct") != "sayver.example.invalid"):
        raise ValueError("The Sayver placeholder must stay in fixtures/sayver.json")
    if not fixture and any(row.get(k, "").lower().rstrip(".").endswith(".invalid") for k in ("direct", "oauthHost")):
        raise ValueError(f"Placeholder host in candidate at {path}")


def definitions(root: Path) -> list[tuple[Path, dict]]:
    resources = root / "resources"
    if root.is_symlink() or resources.is_symlink() or not resources.is_dir():
        raise ValueError("Expected a cloud-apps directory with regular resources")
    sources = {}
    for name in ("providers", "fixtures"):
        for path in files(root / name, ".json"):
            if path.stem in sources:
                raise ValueError(f"Duplicate provider {path.stem}")
            row = read_json(path)
            validate(row, path)
            sources[path.stem] = (path, row)
    order = read_json(root / "provider-order.json")
    if not isinstance(order, list) or not order or not all(isinstance(s, str) for s in order):
        raise ValueError("Expected a nonempty list of slugs in provider-order.json")
    if len(order) != len(set(order)) or set(order) != sources.keys():
        raise ValueError("provider-order.json must include every provider and fixture exactly once")
    icons = set()
    for path in files(resources / "Icons", ".png"):
        with path.open("rb") as stream:
            if stream.read(8) != b"\x89PNG\r\n\x1a\n":
                raise ValueError(f"Invalid PNG header at {path}")
        icons.add(path.stem)
    if icons != sources.keys():
        raise ValueError(f"Unmatched providers or icons: {sorted(icons ^ sources.keys())}")
    return [sources[slug] for slug in order]


def check_candidates(root: Path, rows: list) -> int:
    # Selection is an explicit review decision. A newly added provider stays unlisted.
    eligible = {row["slug"] for path, row in rows if path.parent.name == "providers" and "tool" in row}
    index = read_json(root / "candidates.json")
    if (not isinstance(index, dict) or set(index) != {"format", "candidates"} or
            type(index["format"]) is not int or index["format"] != 1 or not isinstance(index["candidates"], list)):
        raise ValueError("Invalid candidate index")
    selected = set()
    for item in index["candidates"]:
        if (not isinstance(item, dict) or set(item) != {"id", "records", "missing", "collection"}
                or not text(item["id"]) or item["id"] in selected or item["id"] not in eligible
                or item["collection"] != [] or not text(item["records"]) or not text(item["missing"])):
            raise ValueError("Expected a unique unlisted candidate with records and missing work")
        selected.add(item["id"])
    return len(selected)


def sync(root: Path, *, write: bool = False) -> tuple[int, int]:
    rows = definitions(root)
    candidates = check_candidates(root, rows)
    # Keep the original order, compact lines and fixture consumed by the host's tests.
    lines = [json.dumps(row, ensure_ascii=False, separators=(",", ":"), allow_nan=False) for _, row in rows]
    path = root / "resources/catalog.json"
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f"Refusing non-regular output at {path}")
    expected = ("[\n  " + ",\n  ".join(lines) + "\n]\n").encode("utf-8")
    if write:
        path.write_bytes(expected)
    elif not path.is_file() or path.read_bytes() != expected:
        raise ValueError(f"Stale or missing {path}. Run providers.py --write.")
    return candidates, sum(path.parent.name == "fixtures" for path, _ in rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Path to the cloud-apps package")
    parser.add_argument("--write", action="store_true", help="Regenerate the compatibility catalog")
    args = parser.parse_args()
    try:
        candidates, fixtures = sync(args.root, write=args.write)
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
    print(f"Verified unlisted candidates: {candidates}, fixtures: {fixtures}")


if __name__ == "__main__":
    main()
