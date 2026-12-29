"""The scheduled worker only reads completed turns in a registered queue."""
import fcntl
import json
import os
import re

from directory_scope import directory, read, turn


def turns(folder, source):
    with directory(f".personos-{source}-v1", folder) as queue:
        fcntl.flock(queue, fcntl.LOCK_SH)
        if read(queue, "active", 64) != source.encode():
            raise ValueError("Inactive queue")
        names = [name for name in os.listdir(queue) if re.fullmatch("[a-f0-9]{64}\\.json", name)]
        if len(names) > 513:
            raise ValueError("Invalid queue size")
        budget = 7 * 1024 * 1024
        for name in sorted(names):
            raw = read(queue, name, min(512 * 1024, budget))
            budget -= len(raw)
            event = json.loads(raw)
            if set(event) != {"timestamp", "prompt", "answer"}:
                raise ValueError("Invalid event")
            yield turn(name[:-5], event["timestamp"], event["prompt"], event["answer"])
