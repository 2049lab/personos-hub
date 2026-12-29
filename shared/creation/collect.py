"""Read a single Mac grant. Keep all upstream content and credentials out of diagnostics."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import creation
import publish


if __name__ == "__main__":
    os.umask(0o077)
    try:
        payload = sys.stdin.buffer.read(12289)
        if len(payload) > 12288:
            raise ValueError("Oversized grant.")
        grant = json.loads(payload, object_pairs_hook=publish.unique_fields)
        folder = Path(grant["output"])
        if not folder.is_absolute() or folder.is_symlink() or not folder.is_dir():
            raise ValueError("Invalid destination.")
        creation.export(grant["id"], folder, grant["token"])
    except Exception:
        sys.exit("The scheduled collection did not complete.")
