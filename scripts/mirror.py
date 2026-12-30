"""Stage a pinned community release in memory, without importing or running its code."""
from __future__ import annotations

from collections.abc import Callable
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import catalog
import community_docs

Reader = Callable[[str, int], bytes]
MANIFEST_LIMIT = 65536
DOCUMENT_LIMIT = 256 * 1024
MODULE_LIMIT = 1024 * 1024


def _document(data: bytes) -> dict:
    try:
        value = json.loads(data.decode("utf-8"), object_pairs_hook=catalog.unique_object)
    except (ValueError, RecursionError) as exc:
        raise ValueError("Expected a UTF-8 JSON object with unique fields") from exc
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object")
    return value


def _license(data: bytes) -> None:
    """Accept the Hub's MIT terms with the upstream author's own copyright lines."""
    template = (Path(__file__).resolve().parents[1] / "LICENSE").read_text(encoding="utf-8")
    grant = "Permission is hereby granted"
    terms = template[template.index(grant):].split()
    lines = " ".join(data.decode("utf-8").split())
    header, _, body = lines.partition(grant)
    if "copyright" not in header.lower() or (grant + body).split() != terms:
        raise ValueError("Expected an MIT LICENSE with attribution and the standard grant and disclaimer")


def _guide(slug: str, listing: dict) -> bytes:
    # The author controls the original Markdown. Render only validated identifiers here.
    repository = listing["repository"]
    path = f"{repository}/tree/{listing['revision']}"
    if listing["directory"]:
        path += "/" + listing["directory"]
    return (f"# {slug}\n\n"
            f"Published by [{listing['publisher']}]({repository}) · {listing['version']}\n\n"
            f"[Source at this revision]({path}) · [Releases]({repository}/releases) · "
            f"[Feedback]({repository}/issues)\n\n"
            "See the [original setup guide](UPSTREAM.txt) and [connection preview](disclosure.json). "
            "Contribute changes in the publisher's repository.\n\n"
            "[License](LICENSE) · [Distribution permission](PERSONOS.json)\n").encode("utf-8")


def _snapshot(row: dict, read: Reader, prefix: str, files: dict[str, bytes]) -> None:
    """The Mac stages by basename. Move shared modules into the package without changing bytes."""
    spec = row["runtime"]
    upstream = spec["files"]
    names = {Path(relative).name for relative in upstream}
    if "collect.py" not in names or len(names) != len(upstream):
        raise ValueError("Expected a snapshot worker with unique module names")
    # Moving a marker from shared/ to the package root can change the connection form.
    for marker in ("cli_account.py", "repository_scope.py", "gitlab_instance.py"):
        if marker in names and (prefix + marker not in upstream or prefix + "collect.py" not in upstream):
            raise ValueError("Place the account or scope marker beside collect.py in the package root")
    relocated = {}
    for relative, expected in sorted(upstream.items()):
        target = prefix + Path(relative).name
        data = read(relative, MODULE_LIMIT)
        if sha256(data).hexdigest() != expected:
            raise ValueError(f"Upstream digest mismatch for {relative}")
        files[target] = data
        relocated[target] = expected
    spec["files"] = relocated
    if community_docs.is_single_file(row):
        try:
            sample = read(prefix + "example.json", community_docs.EXAMPLE_LIMIT)
        except FileNotFoundError:
            return
        community_docs.example_case(sample)
        files[prefix + "example.json"] = sample


def build(read: Reader, slug: str, repository: str, directory: str, revision: str) -> tuple[dict, dict[str, bytes]]:
    """Read repository-relative paths at exactly revision. Only a missing optional example is ignored."""
    catalog.validate_slug(slug)
    publisher = catalog.validate_origin(repository, directory, revision)
    prefix = f"connectors/{slug}/"

    def fetch(relative: str, limit: int) -> bytes:
        path = f"{directory}/{relative}" if directory else relative
        if len(path) > 1024 or any(len(part) > 255 for part in path.split("/")):
            raise ValueError("Upstream path too long")
        data = read(path, limit)
        # Git normalizes line endings in this Hub. Never silently alter a pinned file's bytes.
        if not isinstance(data, bytes) or len(data) > limit or b"\0" in data or b"\r\n" in data:
            raise ValueError(f"Expected a text file with LF line endings up to {limit} bytes at {path}")
        return data

    marker = fetch(prefix + "PERSONOS.json", 4096)
    if _document(marker) != dict(id=slug, market="2049lab/personos-hub", license="MIT"):
        raise ValueError("Expected explicit MIT distribution permission for this package and market")
    license_data = fetch("LICENSE", MANIFEST_LIMIT)
    _license(license_data)
    row = _document(fetch(prefix + "connector.json", MANIFEST_LIMIT))
    catalog.validate(row)
    if row["id"] != slug or "runtime" not in row:
        raise ValueError("Expected an installable collector matching the requested ID")
    disclosure = fetch(prefix + "disclosure.json", 4096)
    catalog.validate_disclosure(_document(disclosure))
    guide = fetch("README.md", DOCUMENT_LIMIT)
    if not guide.decode("utf-8").strip():
        raise ValueError("Expected the publisher's setup guide")
    files = {prefix + "PERSONOS.json": marker, prefix + "LICENSE": license_data,
             prefix + "UPSTREAM.txt": guide, prefix + "disclosure.json": disclosure}
    if row["runtime"]["type"] == "python-worker-v1":
        _snapshot(row, fetch, prefix, files)

    listing = dict(publisher=publisher, repository=repository, directory=directory, revision=revision,
                   version=row["version"], digest=catalog.manifest_digest(row))
    catalog.validate_listing(listing, row)
    manifest = (json.dumps(row, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    if len(manifest) > MANIFEST_LIMIT:
        raise ValueError("Mirrored manifest exceeds 64 KiB")
    files[prefix + "connector.json"] = manifest
    files[prefix + "README.md"] = _guide(slug, listing)
    return listing, files


def verify(root: Path, slug: str, listing: dict, files: dict[str, bytes]) -> None:
    """Compare the local mirror against a fresh build, including docs and the listing."""
    catalog.validate_slug(slug)
    root = root.resolve()
    folder = root / "connectors" / slug
    descriptor = root / "listings" / (slug + ".json")
    if (folder.parent.is_symlink() or folder.is_symlink() or not folder.is_dir()
            or descriptor.parent.is_symlink() or descriptor.is_symlink() or not descriptor.is_file()
            or descriptor.stat().st_nlink != 1 or descriptor.stat().st_size > 4096
            or _document(descriptor.read_bytes()) != listing):
        raise ValueError(f"Missing or inconsistent mirror or listing for {slug}")
    seen = set()
    for path in folder.iterdir():
        key = path.relative_to(root).as_posix()
        if (key not in files or path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1
                or path.stat().st_size != len(files[key]) or path.read_bytes() != files[key]):
            raise ValueError(f"Unexpected or modified file in the mirror for {slug}")
        seen.add(key)
    if seen != files.keys():
        raise ValueError(f"Missing files in the mirror for {slug}")
