"""Standalone hook. Keep only the paired prompt and visible answer in a private queue."""
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import stat
import sys

CONFIG = {"cursor": ".cursor", "trae": ".trae-cn"}
EVENTS = {"cursor": ("beforeSubmitPrompt", "afterAgentResponse"), "trae": ("UserPromptSubmit", "Stop")}
PRIVATE = re.compile(r"<\s*/?\s*(?:think(?:ing)?|reasoning|tool_(?:call|result|use)|skill-context)\b", re.I)
STATE = "personos-hook-v1"


@contextmanager
def locked(path):
    path = Path(path)
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError("Expected absolute path")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    folder = os.open("/", flags)
    try:
        for name in path.parts[1:]:
            child = os.open(name, flags, dir_fd=folder)
            os.close(folder)
            folder = child
        info = os.fstat(folder)
        if info.st_uid != os.getuid() or info.st_mode & 0o022:
            raise ValueError("Use an owner-controlled directory")
        fcntl.flock(folder, fcntl.LOCK_EX)
        yield folder
    finally:
        os.close(folder)


def read(folder, name, limit=1024 * 1024):
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid():
            raise ValueError("Expected an ordinary private file")
        data = stream.read(limit + 1)
        if len(data) > limit:
            raise ValueError("File too large")
        return data


def write(folder, name, data):
    temp = ".new-" + secrets.token_hex(16)
    fd = os.open(temp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600, dir_fd=folder)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(fd)
        os.replace(temp, name, src_dir_fd=folder, dst_dir_fd=folder)
    except BaseException:
        os.unlink(temp, dir_fd=folder)
        raise


def trim(folder, pattern, count, budget):
    entries = []
    for name in os.listdir(folder):
        if re.fullmatch(pattern, name):
            info = os.stat(name, dir_fd=folder, follow_symlinks=False)
            entries.append((info.st_mtime_ns, name, info.st_size))
    for _, name, size in sorted(entries, reverse=True):
        budget -= size
        count -= 1
        if count < 0 or budget < 0:
            os.unlink(name, dir_fd=folder)


def digest(*parts):
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def capture(queue, source, event):
    name = event.get("hook_event_name")
    if name not in EVENTS[source] or event.get("subagent_id") or event.get("parent_conversation_id"):
        return
    asking = name == EVENTS[source][0]
    if source == "cursor":
        ids = [event.get("conversation_id"), event.get("generation_id")]
        key = "prompt" if asking else "text"
    else:
        ids = [event.get("session_id")]
        key = "prompt" if asking else "last_assistant_message"
    if not all(isinstance(v, str) and v.strip() and len(v) <= 512 for v in ids):
        return
    slot = digest(source, *ids)
    pending = slot + ".pending"
    content = event.get(key)
    valid = (isinstance(content, str) and content.strip() and "\x00" not in content
             and not PRIVATE.search(content) and len(content.encode()) <= 192 * 1024)
    if asking:
        if valid:
            # TRAE supplies a session ID but no per-turn ID. A fresh submission starts a new turn.
            identity = slot if source == "cursor" else digest(slot, secrets.token_hex(16))
            write(queue, pending, json.dumps([identity, content], ensure_ascii=False).encode())
            trim(queue, r"[0-9a-f]{64}\.pending", 64, 4 * 1024 * 1024)
        elif read(queue, pending) is not None:
            os.unlink(pending, dir_fd=queue)
        return
    raw = read(queue, pending)
    if raw is None:
        return
    if valid:
        identity, prompt = json.loads(raw)
        if not re.fullmatch("[a-f0-9]{64}", identity) or not isinstance(prompt, str):
            raise ValueError("Invalid pending prompt")
        target = identity + ".json"
        if read(queue, target) is None:
            record = dict(timestamp=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                          prompt=prompt, answer=content)
            data = json.dumps(record, ensure_ascii=False).encode()
            if len(data) <= 512 * 1024:
                write(queue, target, data)
                trim(queue, r"[0-9a-f]{64}\.json", 512, 6 * 1024 * 1024)
    os.unlink(pending, dir_fd=queue)


def accept():
    raw = sys.stdin.buffer.read(2 * 1024 * 1024 + 1)
    if len(raw) > 2 * 1024 * 1024:
        return
    event = json.loads(raw)
    with locked(Path(__file__).parent) as state:
        registration = json.loads(read(state, "registration.json"))
        if registration.get("paused"):
            return
        source = registration["source"]
        project = registration["project"]
        if project and event.get("workspace_roots") != [project]:
            return
        with locked(registration["queue"]) as queue:
            info = os.fstat(queue)
            if ([info.st_dev, info.st_ino] != registration["identity"]
                    or read(queue, "active") != source.encode()):
                return
            capture(queue, source, event)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        accept()
    except Exception:
        # Fail open without leaking conversation text into the agent or its logs.
        pass
    print('{"continue":true}')
