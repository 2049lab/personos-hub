"""Read local Git commit metadata and publish one snapshot per matching author."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import subprocess
import sys
import tempfile
import time
import unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parent))

import publish
from repository_scope import OID, selection

SOURCE = "git-activity"
MAX_OUTPUT = 4 * 1024 * 1024
MAX_JOB = 12288
LIMIT = 100
MAX_AUTHORS = 5


def author_accounts(value: str) -> dict[bytes, str]:
    """Only use explicitly selected addresses, preserving the single-email account key."""
    emails = value.encode("ascii").lower().split(b",")
    if not 1 <= len(emails) <= MAX_AUTHORS:
        raise ValueError("Choose 1–5 author emails.")
    accounts = {}
    for address in emails:
        email = address.strip(b" ")
        if (len(email) > 254 or email in accounts
                or not re.fullmatch(rb"[^@<>,;\x00-\x20\x7f]+@[^@<>,;\x00-\x20\x7f]+", email)):
            raise ValueError("Invalid or duplicate author email.")
        accounts[email] = hashlib.sha256(b"git-activity/" + email).hexdigest()
    return accounts


def git_log(directory: Path, objects: Path, deadline: float, *args: str) -> bytes:
    # This bare directory has no local config, remotes, hooks or working tree.
    # The only connection to the selected repository is its local object store.
    env = dict(PATH="/usr/bin:/bin", HOME=str(directory), LC_ALL="C",
               GIT_OBJECT_DIRECTORY=str(objects), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null",
               GIT_ALLOW_PROTOCOL="", GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1",
               GIT_ATTR_NOSYSTEM="1", GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
    command = ["/usr/bin/git", "--no-pager", "--git-dir=.", "-c", "core.bigFileThreshold=4m",
               "-c", "core.hooksPath=/dev/null", "log", "--no-ext-diff", "--no-textconv",
               "--no-renames", "--ignore-submodules=all", "--no-notes", "--no-show-signature", *args, "--"]
    end = min(deadline, time.monotonic() + 20)
    data = bytearray()
    with subprocess.Popen(command, cwd=directory, env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
        try:
            with selectors.DefaultSelector() as poll:
                poll.register(proc.stdout, selectors.EVENT_READ)
                while time.monotonic() < end and poll.select(end - time.monotonic()):
                    chunk = os.read(proc.stdout.fileno(), 65536)
                    if not chunk:
                        if proc.wait(timeout=max(0, end - time.monotonic())):
                            raise ValueError("Git failed.")
                        return bytes(data)
                    data.extend(chunk)
                    if len(data) > MAX_OUTPUT:
                        raise ValueError("Git output exceeds limit.")
                raise TimeoutError("Git timeout.")
        finally:
            if proc.poll() is None:
                proc.kill()


def label(value: str, fallback: str, size: int) -> str:
    clean = " ".join("".join(c for c in value if unicodedata.category(c)[0] != "C").split())
    if not clean or any(c in clean for c in "@/\\"):
        return fallback
    return clean.encode()[:size].decode("utf-8", errors="ignore")


def changes(raw: bytes) -> str:
    if not raw.strip():
        return ""
    match = re.fullmatch(rb"(\d+) files? changed(?:, (\d+) insertions?\(\+\))?(?:, (\d+) deletions?\(-\))?",
                         raw.strip())
    if not match:
        raise ValueError("Unexpected Git statistics.")
    files, added, deleted = (int(n or 0) for n in match.groups())
    return f"\nFiles {files}  +{added} −{deleted}"


def snapshot(directory, objects, tips, repo, accounts, now, deadline):
    if not tips:
        return []
    cutoff = now - 30 * 86400
    # First filter raw author emails. Never request subjects or stats for other authors.
    metadata = git_log(directory, objects, deadline, "--max-count=5000", f"--since=@{cutoff}",
                       "--format=%H%x00%ae%x00%at", "-z", *tips)
    fields = metadata.split(b"\0")
    if fields.pop() or len(fields) % 3:
        raise ValueError("Malformed commit metadata.")
    matches = {}
    for index in range(0, len(fields), 3):
        oid, author, timestamp = fields[index:index + 3]
        if not OID.fullmatch(oid) or not timestamp.isdigit():
            raise ValueError("Malformed commit.")
        account = accounts.get(author.lower())
        if account and cutoff <= int(timestamp) <= now:
            matches[oid.decode()] = (int(timestamp), account)
    chosen = sorted(matches, key=lambda k: (-matches[k][0], k))[:LIMIT]
    if not chosen:
        return []
    details = git_log(directory, objects, deadline, "--no-walk=unsorted", "--shortstat",
                      "--format=%x00%H%x00%s%x00", *chosen).split(b"\0")
    if details[0] or len(details) != 3 * len(chosen) + 1:
        raise ValueError("Malformed Git output.")
    rows = []
    for i, oid in enumerate(chosen):
        identity, subject, stat = details[3 * i + 1:3 * i + 4]
        if identity.decode() != oid:
            raise ValueError("Unexpected commit.")
        title = label(repo, "Repository", 96) + " · " + label(subject.decode(errors="replace"), "Commit", 360)
        timestamp, account = matches[oid]
        date = datetime.fromtimestamp(timestamp, timezone.utc).isoformat()
        rows.append(dict(id=oid, title=title, timestamp=date, text=f"{title}\n{oid}{changes(stat)}",
                         source=SOURCE, account=account))
    return rows


def collect(job):
    if job["id"] != SOURCE or not all(isinstance(v, str) for v in job.values()):
        raise ValueError("Invalid Git job.")
    folder = Path(job["output"])
    if not folder.is_absolute() or folder.is_symlink() or not folder.is_dir():
        raise ValueError("Invalid output.")
    accounts = author_accounts(job["account"])
    now = int(time.time())
    deadline = time.monotonic() + 120
    groups = {}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "HEAD").write_text("ref: refs/heads/main\n")
        (root / "refs").mkdir()
        (root / "objects").mkdir()
        for repo, objects, tips in selection(job["repositories"], folder.resolve(strict=True)):
            for record in snapshot(root, objects, tips, repo, accounts, now, deadline):
                rows = groups.setdefault(record["account"], {})
                rows.setdefault(record["id"], record)
    for account, rows in groups.items():
        # Feed validation requires a single account per file. Keep the legacy single-address filename.
        name = "git-activity" if len(accounts) == 1 else "git-activity-" + account
        data = json.dumps(list(rows.values()), ensure_ascii=False).encode()
        publish.publish(folder / (name + ".posfeed"), data)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        payload = sys.stdin.buffer.read(MAX_JOB + 1)
        if len(payload) > MAX_JOB:
            raise ValueError("Job exceeds limit.")
        collect(json.loads(payload, object_pairs_hook=publish.unique_fields))
    except Exception:
        sys.exit("Git activity was not collected. Check the selected repositories and author emails.")
