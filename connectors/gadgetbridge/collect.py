"""Publish a single wearer's daily step summaries from a local Gadgetbridge mirror."""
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
    request = sys.stdin.buffer.read(12289)
    if len(request) > 12288:
        raise ValueError()
    job = json.loads(request, object_pairs_hook=unique_fields)
    if (job.keys() != {"id", "input", "output", "account"} or job["id"] != "gadgetbridge"
            or job["account"] != "local"):
        raise ValueError()
    output = Path(job["output"])
    if not output.is_absolute() or not output.is_dir() or output.is_symlink():
        raise ValueError()
    rows = records(job["input"])
    if rows:
        publish(output / "gadgetbridge.posfeed", json.dumps(rows).encode())


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit("Check the Gadgetbridge mirror, selected Mi Band address and single-user database.")
