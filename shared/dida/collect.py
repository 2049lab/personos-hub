"""Read one Mac grant. Never log upstream responses, URLs or credentials."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import account_scope


if __name__ == "__main__":
    os.umask(0o077)
    try:
        job = json.load(sys.stdin)
        folder = Path(job["output"])
        if not folder.is_absolute() or folder.is_symlink() or not folder.is_dir():
            raise ValueError("Invalid destination.")
        account_scope.export(job["id"], folder, job["token"], job["account"])
    except Exception:
        sys.exit("The scheduled collection did not complete.")
