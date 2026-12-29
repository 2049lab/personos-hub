"""Explicit, reversible registration of a user-level Cursor or TRAE hook."""
import argparse
import json
import os
from pathlib import Path
import re
import shlex
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from receive import CONFIG, EVENTS, STATE, locked, read, write


def strict(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate key")
    return result


def absolute(value):
    path = Path(value)
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError("Expected absolute path")
    if sys.platform == "darwin" and path.parts[1:2] in (("tmp",), ("var",)):
        path = Path("/private", *path.parts[1:])
    return path


def encode(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()


def hook(source, command):
    if source == "cursor":
        return {"command": command}
    return {"hooks": [{"type": "command", "command": command}]}


def configure(previous, source, command, install):
    config = json.loads(previous, object_pairs_hook=strict) if previous is not None else {"version": 1}
    if config.get("version", 1) != 1:
        raise ValueError("Unsupported hook configuration")
    events = config.setdefault("hooks", {})
    entry = hook(source, command)
    for event in EVENTS[source]:
        entries = events.setdefault(event, [])
        if not isinstance(entries, list):
            raise ValueError("Expected hook list")
        if entry in entries:
            if not install:
                entries.remove(entry)
        elif install:
            entries.append(entry)
        if not entries:
            del events[event]
    count = json.dumps(config).count(f"/{STATE}/receive.py")
    if count != (2 if install else 0):
        raise ValueError("Conflicting registration")
    return encode(config)


def register(config, state, root, queue, source, project, previous):
    receiver = Path(__file__).with_name("receive.py").read_bytes()
    interpreter = absolute(sys.executable)
    command = shlex.join([str(interpreter), "-ISB", str(root / STATE / "receive.py")])
    settings = configure(previous, source, command, True)
    old = read(state, "registration.json")
    if old is None and os.listdir(state):
        raise ValueError("Unknown existing installation")
    if old and read(state, "receive.py") != receiver:
        raise ValueError("Uninstall the previous version first")
    with locked(queue) as folder:
        info = os.fstat(folder)
        if info.st_mode & 0o077:
            raise ValueError("Use a private queue")
        registration = dict(source=source, command=command, queue=str(queue), project=project,
                            identity=[info.st_dev, info.st_ino])
        if old and json.loads(old) != registration:
            raise ValueError("Uninstall the previous registration first")
        if old is None and os.listdir(folder) and read(folder, "active") != b"disabled-" + source.encode():
            raise ValueError("Choose a new queue")
        if old and read(folder, "active") != source.encode():
            raise ValueError("Invalid queue")
        if read(config, "hooks.json") != previous:
            raise ValueError("Configuration has changed")
        if old:
            if settings != previous:
                write(config, "hooks.json", settings)
            return
        try:
            write(state, "receive.py", receiver)
            write(state, "registration.json", encode(registration))
            write(folder, "active", source.encode())
            write(config, "hooks.json", settings)
        except Exception:
            for parent, name in ((state, "registration.json"), (state, "receive.py"), (folder, "active")):
                try:
                    os.unlink(name, dir_fd=parent)
                except FileNotFoundError:
                    pass
            raise


def unregister(config, state, queue, source, previous):
    raw = read(state, "registration.json")
    if not raw:
        if previous and f"/{STATE}/receive.py".encode() in previous:
            raise ValueError("Incomplete installation")
        return
    registration = json.loads(raw)
    if registration["source"] != source or registration["queue"] != str(queue):
        raise ValueError("Wrong registration")
    # Revoke capture even if a later manual edit prevents safe removal from hooks.json.
    write(state, "registration.json", encode(dict(registration, paused=True)))
    settings = configure(previous, source, registration["command"], False)
    if read(config, "hooks.json") != previous:
        raise ValueError("Configuration has changed")
    if previous is not None:
        write(config, "hooks.json", settings)
    os.unlink("registration.json", dir_fd=state)
    os.unlink("receive.py", dir_fd=state)
    # The user may have moved the queue. Only touch the originally authorized directory.
    try:
        with locked(queue) as folder:
            info = os.fstat(folder)
            if [info.st_dev, info.st_ino] != registration["identity"]:
                return
            if read(folder, "active") == source.encode():
                write(folder, "active", b"disabled-" + source.encode())
                for name in os.listdir(folder):
                    if re.fullmatch(r"[0-9a-f]{64}\.pending", name):
                        os.unlink(name, dir_fd=folder)
    except FileNotFoundError:
        pass


def setup(action, source, directory, project):
    root = absolute(Path.home()) / CONFIG[source]
    base = absolute(directory)
    queue = base / f".personos-{source}-v1"
    if project:
        project = str(absolute(project).resolve(strict=True))
        if not Path(project).is_dir():
            raise ValueError("Select a project directory")
    if action == "install":
        with locked(base) as folder:
            if queue.name not in os.listdir(folder):
                os.mkdir(queue.name, 0o700, dir_fd=folder)
        root.mkdir(mode=0o700, exist_ok=True)
    elif not root.exists():
        return
    with locked(root) as config:
        previous = read(config, "hooks.json")
        if STATE not in os.listdir(config):
            if action == "uninstall":
                return
            os.mkdir(STATE, 0o700, dir_fd=config)
        with locked(root / STATE) as state:
            if action == "install":
                register(config, state, root, queue, source, project, previous)
            else:
                unregister(config, state, queue, source, previous)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["install", "uninstall"])
    parser.add_argument("source", choices=CONFIG)
    parser.add_argument("directory", help="Existing, dedicated local queue parent (absolute path)")
    parser.add_argument("--project", help="Only accept events from this single-root workspace")
    args = parser.parse_args()
    os.umask(0o077)
    try:
        setup(args.action, args.source, args.directory, args.project)
    except Exception:
        sys.exit("Check the folder and hooks.json. Uninstall an existing registration before switching folders.")
