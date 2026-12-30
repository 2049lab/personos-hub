"""Exchange a single owner-scoped progress proposal with the Mac archive."""
from __future__ import annotations

import json
import os
from pathlib import Path
import stat

MAX_BYTES = 160 * 1024


def enabled() -> bool:
    return os.environ.get("PERSONOS_MAIL_CURSOR") == "1"


def subject_only() -> bool:
    return enabled() and os.environ.get("PERSONOS_MAIL_SUBJECT_ONLY") == "1"


def _validate(data, owner):
    if (not isinstance(owner, str) or not owner or len(owner) > 256
            or not isinstance(data, dict) or set(data) != {"version", "owner", "state", "more"}
            or type(data["version"]) is not int or data["version"] != 1
            or data["owner"] != owner or not isinstance(data["state"], dict)
            or not isinstance(data["more"], bool)):
        raise ValueError("Invalid mailbox progress or account change.")


def load(folder: Path, owner: str) -> dict | None:
    if not enabled():
        return None
    path = Path(folder) / ".mail-state.json"
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES or info.st_nlink != 1:
        raise ValueError("Invalid mailbox progress file.")
    data = json.loads(path.read_bytes())
    _validate(data, owner)
    return data["state"]


def save(folder: Path, owner: str, state: dict, *, more: bool = False) -> None:
    """The host commits this file only after the entire batch is accepted."""
    if not enabled():
        return
    data = dict(version=1, owner=owner, state=state, more=more)
    _validate(data, owner)
    raw = json.dumps(data, separators=(",", ":"), allow_nan=False).encode()
    if len(raw) > MAX_BYTES:
        raise ValueError("Mailbox progress too large.")
    with (Path(folder) / ".mail-next.json").open("xb") as out:
        out.write(raw)
