"""Apply a local record policy between a scheduled collector and the Mac importer."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import runpy
import stat
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
if (HERE / "policy_feed.py").is_file():
    import policy_feed as publish
else:
    import publish

IDENTITY = ("source", "account", "id", "timestamp")


def outputs(folder):
    return sorted(path for path in folder.iterdir() if path.name == ".mail-next.json" or
                  (not path.name.startswith(".") and path.suffix == ".posfeed"))


def run_base(data):
    # Accept both text and binary stdin readers. Leave the private OAuth reply pipe untouched.
    original = sys.stdin
    with io.TextIOWrapper(io.BytesIO(data), encoding="utf-8") as stream:
        sys.stdin = stream
        try:
            runpy.run_path(str(HERE / "base_collect.py"), run_name="__main__")
        except SystemExit as error:
            if error.code not in (0, None):
                raise
        finally:
            sys.stdin = original


def rewrite(path, transform):
    data = path.read_bytes()
    if data.strip() == b"[]":
        path.unlink()
        return
    rows, _ = publish.batch(data)
    kept = []
    for original in rows:
        record = transform(original.copy())
        if record is None:
            continue
        if (type(record) is not dict or record.keys() != original.keys()
                or any(record[field] != original[field] for field in IDENTITY)):
            raise ValueError("A policy can only change title and text.")
        kept.append(record.copy())
    if not kept:
        path.unlink()
        return
    result = json.dumps(kept, ensure_ascii=False, separators=(",", ":")).encode()
    publish.batch(result)
    path.write_bytes(result)


def collect():
    data = sys.stdin.buffer.read(65537)
    if len(data) > 65536:
        raise ValueError("Oversized job.")
    folder = Path(json.loads(data, object_pairs_hook=publish.unique_fields)["output"])
    if not folder.is_absolute() or folder.is_symlink() or not folder.is_dir() or outputs(folder):
        raise ValueError("Expected a fresh output folder.")
    try:
        run_base(data)
        with TemporaryDirectory(dir=folder) as temp:
            stage = Path(temp)
            paths = outputs(folder)
            for path in paths:
                info = path.lstat()
                if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > publish.MAX_BYTES:
                    raise ValueError("Invalid worker output.")
                path.rename(stage / path.name)
            with open(os.devnull, "w") as sink, redirect_stdout(sink), redirect_stderr(sink):
                transform = runpy.run_path(str(HERE / "record_policy.py"))["transform"]
                if not callable(transform):
                    raise ValueError("Invalid policy.")
                for path in paths:
                    if path.suffix == ".posfeed":
                        rewrite(stage / path.name, transform)
            for path in sorted(stage.iterdir(), key=lambda p: p.name == ".mail-next.json"):
                path.rename(folder / path.name)
    except BaseException:
        # A failed policy must never turn a partial feed or a proposed cursor into a successful run.
        for path in outputs(folder):
            if not path.is_dir() or path.is_symlink():
                path.unlink()
        raise


if __name__ == "__main__":
    os.umask(0o077)
    try:
        collect()
    except (Exception, SystemExit):
        sys.exit("The local collection or record policy failed.")
