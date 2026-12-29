"""Bind one scheduled reader to one exact HTTPS origin and path prefix."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
from http import client
from ipaddress import IPv4Address
import json
from pathlib import Path
import re
from urllib.parse import urlencode

import publish

BASE = re.compile(r"https://([a-z0-9.-]{1,253})(?::([1-9][0-9]{0,4}))?((?:/[a-z0-9._~-]+)*)/?",
                  re.I | re.ASCII)
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
SCHEMES = {"linkding": "Token", "home-assistant": "Bearer", "memos": "Bearer", "audiobookshelf": "Bearer"}
REQUIRES_SCOPE = {"linkding", "home-assistant"}


def digest(*parts: str) -> str:
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()


def parse(value: str) -> tuple[str, str, str]:
    base, separator, scope = value.partition("#")
    match = BASE.fullmatch(base)
    if (not match or len(base) > 512 or len(scope) > 1024 or
            (separator and not re.fullmatch(r"[a-zA-Z0-9._,-]+", scope))):
        raise ValueError("Expected an HTTPS instance and an optional scope.")
    host, port, prefix = match.groups()
    host = host.lower()
    labels = host.split(".")
    if not all(LABEL.fullmatch(label) for label in labels):
        raise ValueError("Invalid host.")
    if all(re.fullmatch(r"[0-9]+|0x[0-9a-f]+", label) for label in labels):
        IPv4Address(host)
    if (port and int(port) > 65535) or any(part in (".", "..") for part in prefix.split("/")):
        raise ValueError("Invalid port or path.")
    authority = host if port in (None, "443") else host + ":" + port
    return authority, prefix, scope


def reader(authority: str, prefix: str, slug: str, token: str):
    if not re.fullmatch(r"[!-~]{1,8192}", token):
        raise ValueError("Token required.")
    headers = {"Authorization": SCHEMES[slug] + " " + token, "Accept": "application/json"}
    remaining = 24 * 1024 * 1024
    calls = 0

    def get(path: str, params: dict | None = None):
        nonlocal remaining, calls
        if (not re.fullmatch(r"/api/[a-zA-Z0-9._~:/+-]+", path) or "//" in path or
                any(part in (".", "..") for part in path.split("/")) or calls >= 24):
            raise ValueError("Invalid API route or request limit.")
        route = prefix + path + ("?" + urlencode(params, doseq=True) if params else "")
        if len(route) > 8192:
            raise ValueError("Request too large.")
        calls += 1
        conn = client.HTTPSConnection(authority, timeout=15)
        try:
            conn.request("GET", route, headers=headers)
            reply = conn.getresponse()
            if reply.status != 200:
                raise ValueError("Request failed.")
            limit = min(remaining, 8 * 1024 * 1024)
            data = reply.read(limit + 1)
            if len(data) > limit:
                raise ValueError("Response too large.")
            remaining -= len(data)
            return json.loads(data.decode("utf-8"), object_pairs_hook=publish.unique_fields)
        finally:
            conn.close()
    return get


def run(job: dict, adapter) -> None:
    if (set(job) != {"id", "account", "token", "output"} or not all(isinstance(x, str) for x in job.values())
            or job["id"] != adapter.NAME):
        raise ValueError("Wrong connection.")
    output = Path(job["output"])
    if not output.is_absolute() or output.is_symlink() or not output.is_dir():
        raise ValueError("Invalid output folder.")
    authority, prefix, scope = parse(job["account"])
    if (adapter.NAME in REQUIRES_SCOPE) != bool(scope):
        raise ValueError("Unexpected scope.")
    get = reader(authority, prefix, adapter.NAME, job["token"])
    owner, rows = adapter.read(get, scope, datetime.now(timezone.utc).replace(microsecond=0))
    if not isinstance(owner, str) or not owner.strip() or not isinstance(rows, list):
        raise ValueError("No account identity.")
    account = digest(adapter.NAME, authority, prefix, owner)
    records = []
    for row in rows:
        if set(row) != {"id", "title", "text", "timestamp"} or not isinstance(row["id"], str) or not row["id"]:
            raise ValueError("Missing stable identity.")
        stamp = datetime.fromisoformat(row["timestamp"])
        if stamp.tzinfo is None:
            raise ValueError("Missing timezone.")
        records.append(dict(row, source=adapter.NAME, account=account, id=digest(account, row["id"]),
                            timestamp=stamp.isoformat(timespec="seconds")))
    if records:
        data = json.dumps(records, ensure_ascii=False).encode()
        if job["token"].encode() in data:
            raise ValueError("Refusing credential in response.")
        publish.publish(output / (adapter.NAME + ".posfeed"), data)
