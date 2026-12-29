"""Collect one local app scope. Never log command output or a user's selection."""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parent))

import local_scope
import publish


def invoke(args, script=None):
    # Selection is a single argv value, never interpolated into a script or shell.
    result = subprocess.run(args, input=(script or "").encode(), timeout=90,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    if result.returncode or len(result.stdout) > publish.MAX_BYTES:
        raise ValueError("Local client unavailable.")
    return json.loads(result.stdout.decode(), object_pairs_hook=publish.unique_fields)


def digest(source, identity):
    if not isinstance(identity, str) or not identity.strip() or len(identity.encode()) > 1024:
        raise ValueError("Missing identity.")
    return sha256((source + "/" + identity).encode()).hexdigest()


def clip(value, limit):
    raw = value.encode()
    return value if len(raw) <= limit else raw[:limit - 3].decode(errors="ignore") + "…"


def record(source, account, item):
    title = "".join(c for c in " ".join(item["title"].split()) if unicodedata.category(c) not in ("Cc", "Cf"))
    stamp = datetime.fromisoformat(item["modified"].replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("Missing time zone.")
    return dict(source=source, account=account, id=digest(source, item["id"]),
                title=clip(title.strip() or "Untitled", 512),
                text=clip(item["text"].strip() or title.strip(), 32768),
                timestamp=stamp.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"))


def collect(job):
    if (set(job) != {"id", "account", "output"} or job["id"] != local_scope.SOURCE
            or not all(isinstance(v, str) for v in job.values())):
        raise ValueError("Invalid grant.")
    scope = unicodedata.normalize("NFC", job["account"].strip())
    folder = Path(job["output"])
    if (not scope or len(scope.encode()) > 512 or not scope.isprintable()
            or not folder.is_absolute() or folder.is_symlink() or not folder.is_dir()):
        raise ValueError("Invalid local scope.")
    owner, items = local_scope.read(scope, invoke)
    source = job["id"]
    account = digest(source, owner)
    if not isinstance(items, list) or len(items) > 100:
        raise ValueError("Invalid client response.")
    rows = [record(source, account, item) for item in items]
    if rows:
        rows.sort(key=lambda row: row["id"])
        publish.publish(folder / (source + ".posfeed"), json.dumps(rows, ensure_ascii=False).encode())


if __name__ == "__main__":
    os.umask(0o077)
    try:
        payload = sys.stdin.buffer.read(12289)
        if len(payload) > 12288:
            raise ValueError("Invalid grant.")
        collect(json.loads(payload, object_pairs_hook=publish.unique_fields))
    except Exception:
        sys.exit("Local collection failed. Check the selected scope, app version and permissions.")
