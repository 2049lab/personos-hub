"""Check a source checkout offline with Python 3.11+, Bash and Node.js 22+."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PYTHON = [sys.executable, "-IB"]


def check_sources() -> None:
    private_key = re.compile(rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----")
    for directory, folders, names in os.walk(ROOT):
        folders[:] = sorted(set(folders) - {".git", ".build", ".venv", "__pycache__", "node_modules"})
        for name in sorted(names):
            path = Path(directory) / name
            if path.is_symlink() or path.suffix not in {".py", ".json", ".js", ".mjs", ".sh"}:
                continue
            source = path.read_bytes()
            relative = path.relative_to(ROOT)
            if private_key.search(source):
                raise SystemExit(f"Private key header in {relative}")
            if path.suffix == ".py":
                compile(source, str(relative), "exec")
            elif path.suffix == ".json":
                try:
                    json.loads(source)
                except ValueError as exc:
                    raise SystemExit(f"{relative}: {exc}") from exc
            elif path.suffix == ".sh":
                subprocess.run(["bash", "-n", path], check=True, timeout=10)
            else:
                # Browser .js files use ESM even without a Node package.json.
                result = subprocess.run(["node", "--check", "--input-type=module"], input=source, timeout=10)
                if result.returncode:
                    raise SystemExit(f"Invalid JavaScript in {relative}")


def main() -> None:
    if sys.version_info < (3, 11):
        raise SystemExit("Run these checks with Python 3.11 or newer.")
    check_sources()
    subprocess.run([*PYTHON, "scripts/catalog.py"], cwd=ROOT, check=True, timeout=15)
    subprocess.run([*PYTHON, "scripts/connector.py", "check", str(ROOT)], cwd=ROOT, check=True, timeout=15)
    subprocess.run([*PYTHON, "scripts/check_docs.py"], cwd=ROOT, check=True, timeout=15)
    subprocess.run([*PYTHON, "connectors/cloud-apps/providers.py"], cwd=ROOT, check=True, timeout=15)
    subprocess.run([*PYTHON, "connectors/cloud-apps/check-icons.py", "--check"],
                   cwd=ROOT, check=True, timeout=15)
    for folder, pattern in [
        ("tests", "test_*.py"),
        ("shared/snapshots", "test_*.py"),
        ("connectors/agent-access/tests", "test_connectors.py"),
        ("connectors/cloud-apps/tests", "test_providers.py"),
        ("connectors/weflow/tests", "test_wechat_*.py"),
        ("connectors/git-activity/tests", "test_*.py"),
    ]:
        print(f"Testing {folder}", flush=True)
        # Exclude optional integrations with installed agent CLIs.
        subprocess.run([*PYTHON, "-m", "unittest", "discover", "-s", folder, "-p", pattern],
                       cwd=ROOT, env={**os.environ, "PATH": os.defpath}, check=True, timeout=120)
    subprocess.run(["node", "--test", "connectors/browser/tests/core.test.mjs"],
                   cwd=ROOT, check=True, timeout=60)


if __name__ == "__main__":
    main()
