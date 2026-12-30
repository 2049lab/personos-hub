"""Rebuild the public 0.5.3 manual install ZIP. No store credentials or signing are involved."""
from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
EXPECTED = "kcfaekcoilogeijnbcdoimegpgaapcip"


def build(output: Path) -> None:
    key = (ROOT / "preview-public-key.txt").read_text().strip()
    digest = hashlib.sha256(base64.b64decode(key, validate=True)).hexdigest()
    if digest[:32].translate(str.maketrans("0123456789abcdef", "abcdefghijklmnop")) != EXPECTED:
        raise ValueError("Unexpected public preview identity")
    with tempfile.TemporaryDirectory() as work:
        folder = Path(work) / "Browser"
        subprocess.run(["bash", ROOT / "prepare-browser.sh", folder], check=True)
        info = folder / "manifest.json"
        data = json.loads(info.read_bytes())
        if data["version"] != "0.5.3" or data["optional_permissions"] != ["bookmarks"]:
            raise ValueError("Review the new extension before creating a preview ZIP")
        data["key"] = key
        info.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        with zipfile.ZipFile(output, "x") as archive:
            for path in sorted(folder.rglob("*")):
                if path.is_file():
                    item = zipfile.ZipInfo(path.relative_to(folder).as_posix(), (2026, 12, 30, 0, 0, 0))
                    item.external_attr = 0o100644 << 16
                    archive.writestr(item, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    print(hashlib.sha256(output.read_bytes()).hexdigest(), output.name)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python3 -IB prepare-preview.py <new ZIP outside the checkout>")
    build(Path(sys.argv[1]))
