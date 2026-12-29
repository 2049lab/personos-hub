"""Run an explicitly selected CLI session in a scheduled Mac worker."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish
import session_scope


def main():
    os.umask(0o077)
    data = sys.stdin.buffer.read(12289)
    job = json.loads(data.decode(), object_pairs_hook=publish.unique_fields)
    if len(data) > 12288 or set(job) != {"account", "id", "output"}:
        raise ValueError("Invalid grant")
    folder = Path(job["output"])
    if not folder.is_absolute() or folder.is_symlink() or not folder.is_dir():
        raise ValueError("Invalid folder")
    rows = session_scope.collect(job["id"], job["account"])
    if rows:
        publish.publish(folder / (job["id"] + ".posfeed"), json.dumps(rows, ensure_ascii=False).encode())


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit("Check the CLI session, account ID and calendar and task permissions.")
