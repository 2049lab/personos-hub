"""Run the service named in the grant, with the token provided by the host."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import services


if __name__ == "__main__":
    os.umask(0o077)
    try:
        request = json.load(sys.stdin)
        output = Path(request["output"])
        if not output.is_absolute() or output.is_symlink() or not output.is_dir():
            raise ValueError("Invalid destination.")
        services.export(request["id"], output, request["token"])
    except Exception:
        sys.exit("The scheduled collection did not complete.")
