"""Publish a local KOReader statistics snapshot through the Mac build 22 directory contract."""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from directory_scope import records
from publish import publish, unique_fields


def main():
    os.umask(0o077)
    data = sys.stdin.buffer.read(12289)
    if len(data) > 12288:
        raise ValueError()
    job = json.loads(data, object_pairs_hook=unique_fields)
    if (job.keys() != {"id", "output", "account", "input"} or job["id"] != "koreader"
            or job["account"] != "local"):
        raise ValueError()
    output = Path(job["output"])
    if not output.is_absolute() or not output.is_dir() or output.is_symlink():
        raise ValueError()
    rows = records(job["input"])
    if rows:
        publish(output / "koreader.posfeed", json.dumps(rows, ensure_ascii=False).encode())


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit("Check the KOReader statistics directory or wait for the database to finish syncing.")
