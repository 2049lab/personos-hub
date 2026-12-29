"""Run one scheduled collection without exposing the token or API response in errors."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wanikani


if __name__ == "__main__":
    os.umask(0o077)
    try:
        job = json.load(sys.stdin)
        folder = Path(job["output"])
        if job["id"] != "wanikani" or not folder.is_absolute() or folder.is_symlink() or not folder.is_dir():
            raise ValueError("Invalid grant.")
        wanikani.export(folder, job["token"])
    except Exception:
        sys.exit("The scheduled collection did not complete.")
