"""Run one personal API reader from a Mac connection grant."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import personal


if __name__ == "__main__":
    os.umask(0o077)
    try:
        grant = json.load(sys.stdin)
        folder = Path(grant["output"])
        if not folder.is_absolute() or folder.is_symlink() or not folder.is_dir():
            raise ValueError("Invalid destination.")
        personal.export(grant["id"], folder, grant["token"], grant.get("account"))
    except Exception:
        sys.exit("The scheduled collection did not complete.")
