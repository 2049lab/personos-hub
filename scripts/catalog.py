"""Validate a Hub or rebuild its deterministic source catalog. See docs/format.md."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata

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
    validate(data)
    if data["id"] != path.parent.name:
        raise ValueError("Invalid id or directory mismatch")
    return data


def validate(data: dict) -> None:
    if not isinstance(data, dict) or set(data) not in (FIELDS, FIELDS | {"runtime"}):
        raise ValueError("Expected exactly the v1 fields in docs/format.md")
    if type(data["format"]) is not int or data["format"] != 1:
        raise ValueError("Unsupported format")
    if not isinstance(data["id"], str) or len(data["id"]) > 80 or not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", data["id"]):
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
    if "runtime" in data:
        validate_runtime(data)


FORMATS = ({"eml", "mbox"}, {"ics"}, {"vcf", "vcard"}, {"md", "markdown", "enex"},
           {"vtt", "srt"}, {"csv", "tsv"}, {"html", "htm"}, {"posfeed"})

# These modules select connection forms introduced in Mac build 22.
SCOPES = {
    "local_scope.py": {"local-client"},
    "session_scope.py": {"local-client", "network"},
    "directory_scope.py": {"local-client", "selected-files"},
    "account_scope.py": {"local-client", "network"},
}


def scope_marker(files: dict) -> str | None:
    names = {Path(path).name for path in files}
    markers = names.intersection(SCOPES)
    if not markers:
        return None
    if len(markers) != 1 or names.intersection({"cli_account.py", "repository_scope.py", "gitlab_instance.py"}):
        raise ValueError("A worker must select a single connection form")
    return markers.pop()


def validate_runtime(row: dict) -> None:
    spec = row["runtime"]
    if not isinstance(spec, dict) or row["kind"] != "collector" or row["platforms"] != ["macos"]:
        raise ValueError("Runtime requires a macOS collector")
    if spec.get("type") == "file-profile-v1":
        extensions = spec.get("extensions")
        if (set(spec) != {"type", "extensions"} or not isinstance(extensions, list) or not extensions
                or not all(isinstance(ext, str) for ext in extensions) or len(set(extensions)) != len(extensions)
                or not any(set(extensions) <= family for family in FORMATS)
                or row["permissions"] != ["selected-files"] or row["collection"] != ["scheduled"]
                or row["capabilities"] != ["sync"]):
            raise ValueError("A file profile needs one supported format and selected-files only")
    elif spec.get("type") == "python-worker-v1":
        files = spec.get("files")
        if (set(spec) != {"type", "files"} or not isinstance(files, dict) or not 1 <= len(files) <= 12
                or "sync" not in row["capabilities"] or "local-client" not in row["permissions"]):
            raise ValueError("Expected a local worker with a file digest map")
        for path, digest in files.items():
            if (not path.startswith(("shared/", f'connectors/{row["id"]}/'))
                    or not re.fullmatch(r"(?:[a-z0-9_-]+/)+[a-z0-9_-]+\.py", path)
                    or not isinstance(digest, str) or not re.fullmatch("[a-f0-9]{64}", digest)):
                raise ValueError("Invalid worker path or SHA-256")
        validate_worker(row, files)
    else:
        raise ValueError("Unknown runtime")


def validate_worker(row: dict, files: dict) -> None:
    """Check the entire entry protocol. The host separately decides which bridges it supports."""
    slug = row["id"]
    paths = set(files)
    names = {Path(path).name for path in paths}
    permissions = set(row["permissions"])
    if slug == "weflow":
        required = {"connectors/weflow/worker/wechat_sync.py", "connectors/weflow/worker/wechat_reader.py"}
        if (paths != required or set(row["collection"]) != {"triggered", "scheduled"}
                or set(row["capabilities"]) != {"sync", "import"}
                or permissions != {"local-client", "selected-files"}):
            raise ValueError("Invalid WeFlow bridge contract")
        return
    if row["collection"] != ["scheduled"] or row["capabilities"] != ["sync"]:
        raise ValueError("Expected a scheduled sync worker")
    if paths == {f"connectors/{slug}/{slug}_sync.py", "shared/sync_catalog.py"}:
        if permissions != {"local-client"}:
            raise ValueError("Local client bridges require local-client only")
        return
    if len(names) != len(paths) or "collect.py" not in names:
        raise ValueError("Use unique filenames and one collect.py")
    marker = scope_marker(files)
    if marker:
        if permissions != SCOPES[marker]:
            raise ValueError(f"Unexpected permissions for {marker}")
    elif permissions not in ({"local-client", "selected-files"}, {"local-client", "network"}):
        raise ValueError("Use a supported snapshot permission scope")


def payload(root: Path, row: dict) -> dict[str, bytes]:
    result = {}
    root = root.resolve()
    for relative, expected in row.get("runtime", {}).get("files", {}).items():
        path = root / relative
        if path.resolve() != path or not path.is_file() or path.stat().st_size > 2 ** 20:
            raise ValueError(f"Expected a regular worker file up to 1 MiB: {relative}")
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"Worker digest mismatch: {relative}")
        result[relative] = data
    return result


def collectors(index: dict) -> list[dict]:
    """Read both generations of the v1 collector list, excluding support packages."""
    rows = index["connectors"] + index.get("scoped", [])
    if len({row["id"] for row in rows}) != len(rows):
        raise ValueError("Duplicate collector ID")
    return sorted(rows, key=lambda row: row["id"])


def validate_disclosure(value: dict) -> dict:
    limits = {"reads": 62, "saves": 66, "example": 72}
    if not isinstance(value, dict) or value.keys() != limits.keys():
        raise ValueError("Expected reads, saves and example")
    for name, limit in limits.items():
        line = value[name]
        if (not isinstance(line, str) or not line.strip() or line != line.strip() or len(line) > limit
                or any(unicodedata.category(c) in {"Cc", "Cf", "Cs", "Zl", "Zp"} for c in line)):
            raise ValueError(f"Invalid preview text for {name}")
    return value


def catalog(root: Path) -> bytes:
    packages = root / "connectors"
    if packages.is_symlink() or not packages.is_dir():
        raise ValueError("Missing connectors directory or unexpected symlink")
    index = {"format": 1, "connectors": [], "support": []}
    for directory in sorted(packages.iterdir()):
        if directory.is_symlink():
            raise ValueError(f"Unexpected link {directory}")
        if not directory.is_dir():
            continue
        path = directory / "connector.json"
        try:
            row = manifest(path)
            payload(root, row)
            preview = directory / "disclosure.json"
            if preview.is_symlink():
                raise ValueError("Unexpected preview symlink")
            if preview.exists():
                if row["kind"] != "collector" or not preview.is_file() or preview.stat().st_size > 4096:
                    raise ValueError("Expected a regular collector preview up to 4 KiB")
                content = json.loads(preview.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
                index.setdefault("disclosures", {})[row["id"]] = validate_disclosure(content)
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from exc
        if row["kind"] != "collector":
            group = "support"
        elif scope_marker(row.get("runtime", {}).get("files", {})):
            group = "scoped"
        else:
            group = "connectors"
        index.setdefault(group, []).append(dict(row, manifest=path.relative_to(root).as_posix()))
    if not (index["connectors"] or index["support"] or index.get("scoped")):
        raise ValueError("No connectors found")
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
        rows = collectors(index) + index["support"]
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
