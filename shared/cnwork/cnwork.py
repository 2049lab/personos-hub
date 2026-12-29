"""Support for read-only workers using an existing official CLI login."""
from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import unicodedata

from publish import publish


def run(args: list[str]) -> str:
    reply = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=15, check=False)
    if reply.returncode or not 0 < len(reply.stdout) <= 16 * 1024 * 1024:
        raise ValueError("CLI unavailable")
    return reply.stdout.decode("utf-8")


def query(args: list[str]) -> dict:
    result = json.loads(run(args))
    if (result.get("ok") is not True or result.get("code", 0) != 0 or result.get("dry_run")
            or not isinstance(result.get("data"), dict)):
        raise ValueError("Invalid response")
    if args[0] == "lark-cli" and result.get("identity") != "user":
        raise ValueError("Expected user identity")
    return result["data"]


def cursor(data: dict, field: str, seen: set[str]) -> str:
    value = data.get(field) or ""
    if not value and not data.get("has_more"):
        return ""
    if (not isinstance(value, str) or not value or len(value) > 4096 or value in seen
            or any(not c.isprintable() for c in value)):
        raise ValueError("Invalid page token")
    seen.add(value)
    return value


def clean(value: str | None) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join("".join(c for c in word if unicodedata.category(c) not in ("Cc", "Cf"))
                    for word in value.split()).strip()[:2048]


def utc(value: datetime) -> str:
    if value.tzinfo is None:
        raise ValueError("Missing timezone")
    return value.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def record(key: tuple, title: str, text: str, when: datetime) -> dict:
    # Provider identifiers never become paths, readable account names or record IDs.
    digest = sha256(json.dumps(key, separators=(",", ":")).encode()).hexdigest()
    return dict(id=digest, title=title.encode()[:512].decode("utf-8", "ignore"),
                text=text, timestamp=utc(when))


def main(service) -> None:
    try:
        job = json.load(sys.stdin)
        folder = Path(job["output"])
        owner = job["account"].strip()
        if (job["id"] != service.SOURCE or not folder.is_absolute() or folder.is_symlink()
                or not folder.is_dir() or any(folder.iterdir()) or not owner or len(owner) > 256):
            raise ValueError("Invalid job")
        service.verify(owner)
        rows = service.collect(owner, datetime.now(timezone.utc).replace(microsecond=0))
        # Both CLIs can switch active profiles while the scheduler runs.
        service.verify(owner)
        namespace = sha256(f"{service.SOURCE}/{owner}".encode()).hexdigest()
        unique = {r["id"]: dict(r, source=service.SOURCE, account=namespace) for r in rows}
        if unique:
            payload = json.dumps(list(unique.values()), ensure_ascii=False).encode()
            publish(folder / (service.SOURCE + ".posfeed"), payload)
    except Exception:
        sys.exit("Sync failed. Check the official CLI login, account ID and read permissions.")
