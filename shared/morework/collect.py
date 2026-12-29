"""Receive a scheduled grant and return changed OAuth credentials only through a private pipe."""
import json
import os
from pathlib import Path
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import morework
import publish


def rotated(token):
    print(json.dumps({"refreshToken": token}, separators=(",", ":")), flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        payload = sys.stdin.buffer.read(65537)
        morework.require(len(payload) <= 65536)
        job = json.loads(payload, object_pairs_hook=publish.unique_fields)
        if job["id"] in morework.OAUTH:
            morework.require(stat.S_ISFIFO(os.fstat(1).st_mode))
        morework.export(job, rotated)
    except Exception:
        sys.exit("The scheduled collection did not complete.")
