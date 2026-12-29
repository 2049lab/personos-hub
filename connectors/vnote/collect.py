"""Collect a single explicitly selected local VNote planner directory."""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from directory_scope import snapshot
from publish import publish, unique_fields


def main():
    os.umask(0o077)
    data = sys.stdin.buffer.read(12289)
    if len(data) > 12288:
        raise ValueError("Invalid grant.")
    job = json.loads(data, object_pairs_hook=unique_fields)
    if (not isinstance(job, dict) or job.keys() != {"id", "account", "input", "output"}
            or job["id"] != "vnote" or job["account"] != "local"):
        raise ValueError("Invalid grant.")
    output = Path(job["output"])
    if not output.is_absolute() or output.is_symlink() or not output.is_dir():
        raise ValueError("Invalid output.")
    data = snapshot(job["input"])
    if data:
        publish(output / "vnote.posfeed", data)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit("Check the selected VNote TODO folder, format and access.")
