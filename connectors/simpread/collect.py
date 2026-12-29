"""Run a SimpRead local API grant without exposing request URLs in diagnostics."""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from account_scope import recent
from publish import publish, unique_fields


def main():
    os.umask(0o077)
    data = sys.stdin.buffer.read(12289)
    if len(data) > 12288:
        raise ValueError()
    job = json.loads(data, object_pairs_hook=unique_fields)
    if job.keys() != {"id", "account", "token", "output"} or job["id"] != "simpread":
        raise ValueError()
    output = Path(job["output"])
    if not output.is_absolute() or output.is_symlink() or not output.is_dir():
        raise ValueError()
    rows = recent(job["account"], job["token"])
    if rows:
        publish(output / "simpread.posfeed", json.dumps(rows, ensure_ascii=False).encode())


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit("Check SimpRead Sync Assistant, external read-later access and the API token.")
