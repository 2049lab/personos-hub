"""Check local Markdown links, embedded artwork and collector coverage offline."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from catalog import collectors, unlisted_for
import community_docs

ROOT = Path(__file__).resolve().parents[1]
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?(?:^ {0,3}\1[`~]*[ \t]*$|\Z)", re.M | re.S)
LINK = re.compile(r"""]\(\s*(?:<([^>\n]+)>|([^\s)]+))|\b(href|src|srcset)\s*=\s*["']([^"']+)["']""", re.I)


def destinations(page: Path):
    text = FENCE.sub("", page.read_text(encoding="utf-8"))
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"(`+).*?\1", "", text)
    for angle, plain, attribute, value in LINK.findall(text):
        if attribute.lower() == "srcset":
            for entry in value.split(","):
                if entry.strip():
                    yield entry.split()[0]
        else:
            yield angle or plain or value


def check(root: Path) -> None:
    try:
        community_docs.render(root, check=True)
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from error
    rows = collectors(json.loads((root / "index.json").read_bytes()))
    homes = {root / "README.md", *root.glob("README.zh-CN.md")}
    pages = homes | set(root.glob("CONTRIBUTING.md")) | set(root.glob("docs/*.md"))
    pages.update(root.glob("CONTRIBUTING.*.md"))
    pages.update(root.glob("SECURITY.md"))
    pages.update(root.glob(".github/pull_request_template.md"))
    pages.update(root.glob("connectors/*/README.md"))
    pages.update(root.glob("connectors/task-feed/*.md"))
    for item in rows:
        package = root / "connectors" / item["id"]
        if not package.is_dir():
            raise SystemExit(f"Missing collector directory: {package}")
    unlisted = {root / "connectors" / slug for slug in unlisted_for(root)}
    errors = []
    for page in sorted(pages):
        name = page.relative_to(root)
        if not page.resolve().is_relative_to(root) or not page.is_file():
            errors.append(f"{name}: missing or outside repository")
            continue
        targets = set()
        for raw in destinations(page):
            url = urlsplit(raw)
            if url.netloc or (url.scheme and url.scheme != "file") or not url.path:
                continue
            target = (page.parent / unquote(url.path)).resolve()
            if not target.is_relative_to(root) or not target.exists():
                errors.append(f"{name}: invalid local target {raw!r}")
            else:
                targets.add(target)
        if page in homes:
            for target in targets:
                if target in unlisted or target.parent in unlisted:
                    errors.append(f"{name}: links to an unlisted collector: {target.relative_to(root)}")
            for item in rows:
                slug = item["id"]
                package = root / "connectors" / slug
                guides = {package, package / "README.md", root / f"docs/{slug}.md"}
                guides.update(root.glob(f"docs/{slug}-*.md"))
                if targets.isdisjoint(guides):
                    errors.append(f"{name}: missing collector link for {slug}")
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Verified {len(pages)} documents and {len(rows)} collector links per homepage")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    check(parser.parse_args().root.resolve())
