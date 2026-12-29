"""Turn a bounded local notebook or review window into a single stable snapshot."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sys
import unicodedata
from urllib.parse import quote_plus

sys.path.insert(0, str(Path(__file__).resolve().parent))
from publish import MAX_BYTES, publish


def snapshot(source, owner, entries, token):
    account = hashlib.sha256(f"{source}\0{owner}".encode()).hexdigest()
    encoded = []
    size = 2
    for identifier, title, text, timestamp in entries:
        title = "".join(" " if unicodedata.category(c) in ("Cc", "Cf") else c for c in title)
        title = " ".join(title.split()).encode()[:512].decode("utf-8", errors="ignore")
        if not text.strip() or "\0" in text or len(text.encode()) > 256 * 1024:
            continue
        item = dict(source=source, account=account, id=identifier, title=title or source,
                    text=text, timestamp=timestamp)
        if token and any(secret in field for secret in (token, quote_plus(token)) for field in (text, title)):
            raise ValueError()
        data = json.dumps(item, separators=(",", ":"), ensure_ascii=False).encode()
        size += len(data) + 1
        if size > MAX_BYTES:
            break
        encoded.append(data)
    return b"[" + b",".join(encoded) + b"]" if encoded else None


def main():
    os.umask(0o077)
    data = sys.stdin.buffer.read(12289)
    if len(data) > 12288:
        raise ValueError()
    job = json.loads(data)
    source, output, token = job["id"], Path(job["output"]), job.get("token", "")
    if not output.is_absolute() or not output.is_dir() or output.is_symlink():
        raise ValueError()
    if source == "obsidian":
        from directory_scope import read_vault
        if token or job["account"] != "local":
            raise ValueError()
        owner, rows = read_vault(job["input"])
    else:
        from account_scope import read_notebook
        owner, rows = read_notebook(source, job["account"], token)
    feed = snapshot(source, owner, rows, token)
    if feed:
        publish(output / (source + ".posfeed"), feed)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit("Check the local app, selected library and access settings.")
