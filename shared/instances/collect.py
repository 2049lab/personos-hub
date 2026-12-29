"""Run one installed adapter. Request failures must not leak tokens or response bodies."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import account_scope
import endpoint
import publish

if __name__ == "__main__":
    os.umask(0o077)
    try:
        data = sys.stdin.buffer.read(12289)
        if len(data) > 12288:
            raise ValueError("Request too large.")
        endpoint.run(json.loads(data, object_pairs_hook=publish.unique_fields), account_scope)
    except Exception:
        sys.exit("Check the HTTPS address, read access and selected scope.")
