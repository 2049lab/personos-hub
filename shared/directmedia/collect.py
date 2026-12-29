"""Receive one scheduled job. Only rotated credentials may enter the private return pipe."""
from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import directmedia
import publish


def return_token(token: str) -> None:
    line = json.dumps({"refreshToken": token}, separators=(",", ":"))
    if len(line) >= 8192:
        raise ValueError("Invalid refresh token.")
    print(line, flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        payload = sys.stdin.buffer.read(65537)
        if len(payload) > 65536:
            raise ValueError("Invalid request.")
        job = json.loads(payload, object_pairs_hook=publish.unique_fields)
        if job["id"] in directmedia.OAUTH and not stat.S_ISFIFO(os.fstat(1).st_mode):
            raise ValueError("A private return pipe is required.")
        directmedia.export(job, return_token)
    except Exception:
        sys.exit("The scheduled collection did not complete.")
