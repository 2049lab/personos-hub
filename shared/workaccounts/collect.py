"""Read a single Keychain grant on stdin. Keep all server and record details out of logs."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import workaccounts


if __name__ == "__main__":
    os.umask(0o077)
    try:
        request = json.load(sys.stdin)
        folder = Path(request["output"])
        if not folder.is_absolute() or folder.is_symlink() or not folder.is_dir():
            raise ValueError("Invalid destination.")
        workaccounts.export(request["id"], folder, request["token"], request.get("account"))
    except Exception:
        sys.exit("The scheduled collection did not complete.")
