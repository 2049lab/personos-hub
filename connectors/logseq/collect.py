"""Publish one Logseq graph snapshot under the Mac directory grant."""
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
        raise ValueError()
    job = json.loads(data, object_pairs_hook=unique_fields)
    if (job.keys() != {"id", "output", "account", "input"} or job["id"] != "logseq"
            or job["account"] != "local"):
        raise ValueError()
    output = Path(job["output"])
    if not output.is_absolute() or output.is_symlink() or not output.is_dir():
        raise ValueError()
    feed = snapshot(job["input"])
    if feed:
        publish(output / "logseq.posfeed", feed)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit("Check the selected Logseq file graph and directory access.")
