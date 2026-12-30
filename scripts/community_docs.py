"""Render the reviewed community catalog and validate optional example data without running a worker."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import catalog

START = "<!-- personos:community -->"
END = "<!-- /personos:community -->"
PAGES = {
    "README.md": ("## File imports", "Community collectors", "Collector | Publisher | Release"),
    "README.zh-CN.md": ("## 文件导入", "社区采集器", "采集器 | 发布者 | 收录版本"),
}
EXAMPLE_LIMIT = 65536


def is_single_file(row: dict) -> bool:
    runtime = row.get("runtime", {})
    files = runtime.get("files", {})
    special = {"repository_scope.py", "cli_account.py", "gitlab_instance.py"}
    return (runtime.get("type") == "python-worker-v1"
            and set(row["permissions"]) == {"local-client", "selected-files"}
            and not catalog.scope_marker(files)
            and special.isdisjoint(Path(name).name for name in files))


def example_case(data: bytes) -> dict:
    """Map a literal UTF-8 sample to one selected-file test. All runner options stay host-owned."""
    if len(data) > EXAMPLE_LIMIT:
        raise ValueError("Expected an example up to 64 KiB")
    try:
        value = json.loads(data.decode("utf-8"), object_pairs_hook=catalog.unique_object)
    except RecursionError as exc:
        raise ValueError("Expected a flat example.json object") from exc
    if not isinstance(value, dict):
        raise ValueError("Expected a flat example.json object")
    if (set(value) != {"filename", "input", "expected"}
            or not all(isinstance(field, str) and field.strip() for field in value.values())):
        raise ValueError("Expected filename, input and expected text in example.json")
    name = value["filename"]
    if (not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,62}\.[a-z0-9]{1,12}", name)
            or name.lower() == "wire.json" or name.endswith((".py", ".pyc", ".pyo", ".pth"))):
        raise ValueError("Use one plain sample filename with a data extension")
    expected = value["expected"]
    if not expected.isprintable() or len(expected) > 256:
        raise ValueError("Expected a short, printable marker in example.json")
    return dict(job={}, file=(name, value["input"].encode("utf-8")), expected=expected)


def _table(index: dict) -> list[str]:
    listings = index.get("listings", {})
    packages = {row["id"]: row for row in catalog.collectors(index)}
    if not isinstance(listings, dict) or not listings.keys() <= packages.keys():
        raise ValueError("Unknown community listing")
    lines = []
    for slug, listing in sorted(listings.items()):
        row = packages[slug]
        catalog.validate_listing(listing, row)
        # Keep Markdown syntax, HTML, table separators and account mentions out of untrusted labels.
        label = "".join(c if c.isalnum() or c in " -" else f"&#{ord(c)};" for c in row["name"])
        repo = listing["repository"]
        lines.append(f"| [{label}](connectors/{slug}/) | [{listing['publisher']}]({repo}) "
                     f"| [{listing['version']}]({repo}/commit/{listing['revision']}) |")
    return lines


def _page(contents: str, rows: list[str], anchor: str, title: str, headings: str) -> str:
    if START in contents or END in contents:
        if (contents.count(START) != 1 or contents.count(END) != 1
                or contents.index(END) < contents.index(START)):
            raise ValueError("Unexpected community table markers")
        before, _, rest = contents.partition(START)
        _, _, after = rest.partition(END)
        contents = before + after.removeprefix("\n\n")
    if not rows:
        return contents
    block = "\n".join([START, f"## {title}", "", f"| {headings} |", "| --- | --- | --- |", *rows, END, "", ""])
    # A custom Hub can reuse the renderer with a shorter homepage.
    match = re.search(r"^" + re.escape(anchor) + "$", contents, re.MULTILINE)
    offset = match.start() if match else len(contents)
    prefix = contents[:offset]
    if prefix and not prefix.endswith("\n\n"):
        prefix += "\n" if prefix.endswith("\n") else "\n\n"
    return prefix + block + contents[offset:]


def render(root: Path, *, check: bool = False) -> None:
    rows = _table(json.loads((root / "index.json").read_bytes(), object_pairs_hook=catalog.unique_object))
    changes = {}
    for name, layout in PAGES.items():
        page = root / name
        if not rows and not page.exists():
            continue
        if page.is_symlink() or not page.is_file() or page.stat().st_nlink != 1:
            raise ValueError(f"Expected a regular homepage at {name}")
        current = page.read_bytes().decode("utf-8")
        updated = _page(current, rows, *layout)
        if current != updated:
            changes[page] = updated
    if check and changes:
        raise ValueError("Stale community table. Run python3.11 -IB scripts/community_docs.py")
    for page, contents in changes.items():
        page.write_text(contents, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        render(args.root, check=args.check)
    except (OSError, KeyError, ValueError) as exc:
        sys.exit(str(exc))
