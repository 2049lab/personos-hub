"""Read a reviewed job from the host. Never print account information or service errors."""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish
import teamdocs


if __name__ == "__main__":
    os.umask(0o077)
    try:
        payload = sys.stdin.buffer.read(65537)
        if len(payload) > 65536:
            raise ValueError("Invalid request.")
        teamdocs.export(json.loads(payload, object_pairs_hook=publish.unique_fields))
    except Exception:
        sys.exit("The scheduled collection did not complete.")
