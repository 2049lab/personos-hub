"""Accept a single grant from the Mac and keep upstream data out of diagnostics."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import account_scope


if __name__ == "__main__":
    os.umask(0o077)
    try:
        grant = json.load(sys.stdin)
        folder = Path(grant["output"])
        if not folder.is_absolute() or folder.is_symlink() or not folder.is_dir():
            raise ValueError("Invalid output folder.")
        account_scope.export(grant["id"], folder, grant["token"], grant["account"])
    except Exception:
        sys.exit("Unable to read the selected writing activity.")
