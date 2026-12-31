"""Validate a Hub or rebuild its deterministic source catalog. See docs/format.md."""
from __future__ import annotations

import argparse
from collections.abc import Iterator
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata

# Reviewed authorship for native packages shipped with the host. Never read this from a remote index.
BUNDLED_CONTRIBUTORS = {"weflow": "zhangjunmengyang"}

# The public catalog admits reviewed collectors and separately verified community releases.
OFFICIAL_COLLECTORS = frozenset({
    "agent-sessions", "app-activity", "apple-contacts", "apple-health", "apple-mail", "apple-notes",
    "apple-planner", "browser", "calendar-exports", "calibre", "contact-exports", "copilot", "cursor",
    "file-import", "git-activity", "local-folder", "logseq", "mail-exports",
    "note-exports", "obsidian", "table-exports", "things", "trae",
    "transcript-exports", "weflow", "zotero-local",
})

# Keep compatibility sources and tests in-tree. The Mac also applies this list to old official feeds.
OFFICIAL_UNLISTED = frozenset({
    "airtable", "amazingmarvin", "anki", "asana", "attio", "audiobookshelf", "bangumi", "bear",
    "beeminder", "bitbucket", "box-live", "calcom", "calendly", "capsulecrm", "chatgpt", "chrome",
    "claude", "clickup", "clockify", "confluence", "dart", "devto", "dida", "dingtalk", "discord",
    "discord-live", "dropbox-live", "eventbrite", "exist", "fathom", "feishu", "figma", "flomo",
    "gadgetbridge", "github", "githubnotifications", "gitlab", "gmail", "googlecalendar",
    "googlechat", "googleclassroom", "googlecontacts", "googledocs", "googledrive", "googlemeet",
    "googlesheets", "googleslides", "googletasks", "habitica", "habitify", "harvest", "hevy",
    "home-assistant", "huggingface", "instapaper", "jira", "joplin", "karakeep", "koreader", "lichess",
    "linear", "linkding", "linkhut", "listenbrainz", "mastodon", "memos", "microsoft-365", "miniflux",
    "monday", "notion", "pagerduty", "pinboard", "pipedrive", "pushbullet", "raindrop",
    "readwise", "readwisereader", "rescuetime", "safari", "sentry", "simpread", "siyuan", "slack",
    "slack-live", "splitwise", "spotify", "strava", "task-feed", "telegram", "tencent-meeting",
    "ticktick", "todoist", "toggl", "trello", "v2ex", "vnote", "wakatime", "wanikani", "webex", "wecom",
    "whatsapp", "wordpress", "wrike", "youtube", "yuque", "zhihu", "zoho-office", "zoom",
    "zotero",
})
OFFICIAL_ROOT = Path(__file__).resolve().parents[1]


def unlisted_for(root: Path) -> frozenset[str]:
    """A separate market can have its own package with the same ID."""
    return OFFICIAL_UNLISTED if root.resolve() == OFFICIAL_ROOT else frozenset()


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


def validate_slug(slug: str) -> str:
    if not isinstance(slug, str) or len(slug) > 80 or not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", slug):
        raise ValueError("Invalid id or directory mismatch")
    return slug


def validate(data: dict) -> None:
    if not isinstance(data, dict) or set(data) not in (FIELDS, FIELDS | {"runtime"}):
        raise ValueError("Expected exactly the v1 fields in docs/format.md")
    if type(data["format"]) is not int or data["format"] != 1:
        raise ValueError("Unsupported format")
    validate_slug(data["id"])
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


def validate_origin(repository: str, directory: str, revision: str) -> str:
    """Check a pinned GitHub origin before any network or filesystem access."""
    if not isinstance(repository, str) or len(repository) > 160:
        raise ValueError("Expected a GitHub repository URL")
    match = re.fullmatch(r"https://github[.]com/([A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)/([A-Za-z0-9._-]{1,100})",
                         repository)
    if (not match or len(match[1]) > 39 or match[2] in {".", ".."} or match[2].lower().endswith(".git")):
        raise ValueError("Expected https://github.com/owner/repo")
    if not isinstance(directory, str) or len(directory) > 255:
        raise ValueError("Expected an empty or relative upstream directory")
    if directory and any(not re.fullmatch("[A-Za-z0-9._-]+", part) or part.lower() in {".", "..", ".git"}
                         for part in directory.split("/")):
        raise ValueError("Invalid upstream directory")
    if not isinstance(revision, str) or not re.fullmatch("[a-f0-9]{40}", revision):
        raise ValueError("Expected a full lowercase Git commit SHA")
    return match[1]


def manifest_digest(row: dict) -> str:
    """Use the same bytes as the Mac installation receipt, excluding the index path."""
    spec = {key: value for key, value in row.items() if key != "manifest"}
    data = json.dumps(spec, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def validate_listing(value: dict, row: dict) -> dict:
    """Bind one community release to the exact manifest served by this Hub."""
    fields = {"publisher", "repository", "directory", "revision", "version", "digest"}
    if not isinstance(value, dict) or set(value) != fields:
        raise ValueError("Expected the six community listing fields")
    owner = validate_origin(value["repository"], value["directory"], value["revision"])
    if value["publisher"] != owner:
        raise ValueError("Publisher must match the GitHub owner")
    spec = dict(row)
    path = spec.pop("manifest", None)
    validate(spec)
    prefix = f"connectors/{spec['id']}/"
    if "manifest" in row and path != prefix + "connector.json":
        raise ValueError("Unexpected listing manifest path")
    runtime = spec.get("runtime", {})
    files = runtime.get("files", {})
    if runtime.get("type") != "file-profile-v1" and (
        "collect.py" not in {Path(file).name for file in files}
        or any(not file.startswith(prefix) for file in files)
    ):
        raise ValueError("Community packages require a file profile or self-contained snapshot worker")
    if value["version"] != spec["version"] or value["digest"] != manifest_digest(spec):
        raise ValueError("Listing version or digest does not match the mirrored manifest")
    return value


def listing_files(root: Path) -> Iterator[Path]:
    """Read only ordinary, uniquely named registration files."""
    directory = root / "listings"
    if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
        raise ValueError("Expected an unlinked listings directory")
    if directory.is_dir():
        for path in sorted(directory.iterdir()):
            if (path.suffix != ".json" or path.is_symlink() or not path.is_file()
                    or path.stat().st_nlink != 1 or path.stat().st_size > 4096):
                raise ValueError("Expected listings/<id>.json files up to 4 KiB")
            validate_slug(path.stem)
            yield path


def catalog(root: Path, *, source: Path | None = None) -> bytes:
    """Validate all sources, using the original market policy for staged updates."""
    unlisted = unlisted_for(source or root)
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
                validate_disclosure(content)
                if row["id"] not in unlisted:
                    index.setdefault("disclosures", {})[row["id"]] = content
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from exc
        if row["id"] in unlisted:
            continue
        if row["kind"] != "collector":
            group = "support"
        elif scope_marker(row.get("runtime", {}).get("files", {})):
            group = "scoped"
        else:
            group = "connectors"
        index.setdefault(group, []).append(dict(row, manifest=path.relative_to(root).as_posix()))
    if not (index["connectors"] or index["support"] or index.get("scoped")):
        raise ValueError("No connectors found")
    by_id = {item["id"]: item for item in collectors(index)}
    for listing in listing_files(root):
        slug = listing.stem
        if slug not in by_id or slug not in index.get("disclosures", {}):
            raise ValueError(f"{listing}: expected a mirrored collector and connection preview")
        value = json.loads(listing.read_bytes(), object_pairs_hook=unique_object)
        index.setdefault("listings", {})[slug] = validate_listing(value, by_id[slug])
    if (source or root).resolve() == OFFICIAL_ROOT:
        official = by_id.keys() - index.get("listings", {}).keys()
        if official != OFFICIAL_COLLECTORS:
            changed = ", ".join(sorted(official ^ OFFICIAL_COLLECTORS))
            raise ValueError(f"Official collectors differ from the reviewed catalog: {changed}")
    return (json.dumps(index, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def require_published(root: Path, slugs: list[str]) -> None:
    """Check the public catalog before producing a ZIP for distribution."""
    if root.resolve() == OFFICIAL_ROOT:
        available = {row["id"] for row in collectors(json.loads(catalog(root)))}
        if not set(slugs) <= available:
            raise ValueError("A requested collector is no longer published by this Hub.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=OFFICIAL_ROOT)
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
