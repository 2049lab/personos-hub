"""Create, check and package standalone PersonOS Hubs. See docs/develop.md."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory

TOOLS = Path(__file__).resolve().parent
sys.path[:0] = [str(TOOLS), str(TOOLS.parent / "shared/snapshots")]
import catalog
import package
import publish


EXAMPLE = dict(id="garden-1", title="Window garden", text="Plant basil.", timestamp="2026-04-02T09:00:00Z")
WORKER = '''"""Convert one selected JSON entry to a PersonOS snapshot."""
import json
import os
from pathlib import Path
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish


def collect(request):
    path = Path(request["input"])
    output = Path(request["output"])
    if sys.platform == "darwin" and path.parts[1:2] in (("tmp",), ("var",)):
        path = Path("/private", *path.parts[1:])
    if not path.is_absolute() or not output.is_absolute() or path.resolve() != path:
        raise ValueError("Expected absolute local paths without links.")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not 0 < info.st_size <= publish.MAX_BYTES:
            raise ValueError("Choose an ordinary JSON file up to 8 MiB.")
        raw = stream.read(info.st_size + 1)
        if len(raw) != info.st_size or info.st_mtime_ns != os.fstat(fd).st_mtime_ns:
            raise ValueError("Input changed during the read.")
    entry = json.loads(raw, object_pairs_hook=publish.unique_fields)
    record = {key: entry[key] for key in ("id", "title", "text", "timestamp")}
    record.update(source=request["id"], account=request["account"])
    publish.publish(output / "records.posfeed", json.dumps([record], ensure_ascii=False).encode())


if __name__ == "__main__":
    try:
        collect(json.load(sys.stdin))
    except (ValueError, KeyError, TypeError, OSError, RecursionError):
        sys.exit("Invalid input or inaccessible output.")
'''


def encode(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()


def safe_path(path):
    # Support sibling checkouts while retaining the link checks on the remaining path.
    parent = Path.cwd()
    while path.parts[:1] == ("..",):
        parent, path = parent.parent, Path(*path.parts[1:])
    path = parent / path
    if sys.platform == "darwin" and path.parts[1:2] in (("tmp",), ("var",)):
        path = Path("/private", *path.parts[1:])
    if path.resolve() != path:
        raise ValueError("Choose a direct path without links or parent traversals.")
    return path


def read(path, limit=publish.MAX_BYTES):
    path = safe_path(path)
    if not path.is_file() or path.stat().st_nlink != 1 or path.stat().st_size > limit:
        raise ValueError(f"Expected a regular, unlinked file up to {limit} bytes: {path.name}")
    return path.read_bytes()


def replace(path, data):
    if path.is_symlink() or (path.exists() and (not path.is_file() or path.stat().st_nlink != 1)):
        raise ValueError("Refusing to replace a link or special file.")
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        try:
            tmp.write(data)
            tmp.close()
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def profile_fixture(ext):
    if ext == "posfeed":
        return encode([dict(EXAMPLE, source="garden", account="demo")])
    if ext in {"csv", "tsv"}:
        return "title,text,date\nGarden,Plant basil,2026-04-02\n".replace(",", "\t" if ext == "tsv" else ",").encode()
    if ext in {"md", "markdown"}:
        return b"# Garden\n\nPlant basil.\n"
    if ext in {"vcf", "vcard"}:
        return b"BEGIN:VCARD\r\nVERSION:3.0\r\nFN:Garden Club\r\nEMAIL:club@example.invalid\r\nEND:VCARD\r\n"
    if ext in {"html", "htm"}:
        return (b'<!DOCTYPE NETSCAPE-Bookmark-file-1>\n<DL><p>\n'
                b'<DT><A HREF="https://example.invalid/" ADD_DATE="1775120400">Garden</A>\n</DL><p>\n')
    if ext in {"eml", "mbox"}:
        prefix = b"From club@example.invalid Thu Apr  2 09:00:00 2026\n" if ext == "mbox" else b""
        return prefix + (b"From: club@example.invalid\nSubject: Garden\nDate: Thu, 02 Apr 2026 09:00:00 +0000\n"
                         b"Message-ID: <garden@example.invalid>\n\nPlant basil.\n")
    return {
        "ics": (b"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Example//Garden//EN\r\nBEGIN:VEVENT\r\n"
                b"UID:garden@example.invalid\r\nDTSTAMP:20260402T090000Z\r\nDTSTART:20260402T090000Z\r\n"
                b"SUMMARY:Plant basil\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"),
        "enex": (b"<en-export><note><title>Garden</title><content><![CDATA[<en-note>Plant basil.</en-note>]]>"
                 b"</content><created>20260402T090000Z</created></note></en-export>"),
        "srt": b"1\n00:00:01,000 --> 00:00:03,000\nPlant basil.\n",
        "vtt": b"WEBVTT\n\n00:00:01.000 --> 00:00:03.000\nPlant basil.\n",
    }[ext]


def starter_preview(extensions):
    sample = f"{EXAMPLE['title']} · {EXAMPLE['text']}"
    if not extensions:
        return dict(reads="One record from a selected JSON file up to 8 MiB",
                    saves="Title, text, event time, source, account label and record ID",
                    example=sample)
    formats = " ".join("." + ext for ext in extensions)
    ext = extensions[0]
    if ext in {"eml", "mbox"}:
        saves = "Subject, sender, recipients, date and message text"
        example = "Garden · club@example.invalid · Plant basil."
    elif ext == "ics":
        saves, example = "Event title, times, location, notes and recurrence rule", "09:00 UTC · Plant basil"
    elif ext in {"vcf", "vcard"}:
        saves, example = "Name, organization, phones, emails and addresses", "Garden Club · club@example.invalid"
    elif ext in {"md", "markdown", "enex"}:
        saves, example = "Note title, text and creation time when available", "Garden · Plant basil."
    elif ext in {"vtt", "srt"}:
        saves, example = "Filename, caption text and cue times", "00:01–00:03 · Plant basil."
    elif ext in {"csv", "tsv"}:
        saves, example = "Column names, cell values and recognized dates", "Garden · Plant basil · 2026-04-02"
    elif ext in {"html", "htm"}:
        saves, example = "Bookmark title and URL", "Garden · https://example.invalid/"
    elif ext == "posfeed":
        saves, example = "Source, title, text and event time", sample
    else:
        raise ValueError(f"Missing sample preview for {ext}.")
    return dict(reads=f"{formats} files in the selected folder (top level)", saves=saves, example=example)


def starter_checks(slug, extensions):
    tool = "python3.11 -IB ../personos-hub/scripts/connector.py"
    intro = ("## Try the sample\n\n"
             "Run these commands from this directory with Python 3.11 or newer. "
             "Replace `../personos-hub` with the path to your trusted "
             "[Hub checkout](https://github.com/2049lab/personos-hub).\n\n")
    if extensions:
        return (intro + f"```sh\n{tool} check .\n{tool} pack . {slug}\n```\n\n"
                "The ZIP contains a file profile. To try the built-in parser, install the ZIP "
                f"in a disposable Mac library and select `fixtures/{slug}/`, which contains "
                f"`fixtures/{slug}/sample.{extensions[0]}`. Disconnect after the import.\n\n")
    return (intro + "Check the catalog and expected record without running the worker.\n\n"
            f"```sh\n{tool} check .\n{tool} fixture fixtures/{slug}/expected.posfeed\n```\n\n"
            f"Review `connectors/{slug}/collect.py` and `shared/publish.py` first. "
            "The test runs this code with your full user permissions.\n\n"
            f"```sh\n{tool} test . {slug} --trust-worker\n```\n\n"
            f"Expect one record with title **{EXAMPLE['title']}** and text **{EXAMPLE['text']}** "
            "on both reads. When the temporary input disappears, the worker must exit "
            "with status 1 and publish no feed. Package the verified collector in `dist/`.\n\n"
            f"```sh\n{tool} pack . {slug}\n```\n\n"
            "After changing code, bump the manifest version, review the declared files "
            f"and run `{tool} update .` before repeating the checks.\n\n")


def init(root, slug, extensions):
    official = json.loads((TOOLS.parent / "index.json").read_bytes())
    if slug in catalog.OFFICIAL_UNLISTED or any(
            item["id"] == slug for item in catalog.collectors(official) + official["support"]):
        raise ValueError("Choose an ID distinct from the official Hub.")
    files = {}
    if extensions:
        runtime = dict(type="file-profile-v1", extensions=extensions)
    else:
        if len(slug) > 64:
            raise ValueError("The sample feed source ID must fit in 64 characters.")
        license_text = (TOOLS.parent / "LICENSE").read_text(encoding="utf-8")
        notice = "".join("# " + line + "\n" for line in license_text.splitlines())
        files = {f"connectors/{slug}/collect.py": WORKER.encode(),
                 "shared/publish.py": notice.encode() + Path(publish.__file__).read_bytes()}
        runtime = dict(type="python-worker-v1", files={k: sha256(v).hexdigest() for k, v in files.items()})
    row = dict(format=1, id=slug, name=slug.replace("-", " ").title(), version="0.1.0",
               kind="collector", collection=["scheduled"], platforms=["macos"], capabilities=["sync"],
               permissions=["selected-files"] if extensions else ["local-client", "selected-files"],
               sources=[slug], runtime=runtime)
    catalog.validate(row)
    files[f"connectors/{slug}/connector.json"] = encode(row)
    files[f"connectors/{slug}/disclosure.json"] = encode(catalog.validate_disclosure(starter_preview(extensions)))
    files[f"connectors/{slug}/PERSONOS.example.json"] = encode(
        dict(id=slug, market="2049lab/personos-hub", license="MIT")
    )
    if extensions:
        files[f"fixtures/{slug}/sample.{extensions[0]}"] = profile_fixture(extensions[0])
    else:
        files[f"fixtures/{slug}/input.json"] = encode(EXAMPLE)
        files[f"fixtures/{slug}/expected.posfeed"] = encode([dict(EXAMPLE, source=slug, account="demo")])
        files[f"connectors/{slug}/example.json"] = encode(
            dict(filename="plant.json", input=encode(EXAMPLE).decode(), expected=EXAMPLE["text"])
        )
    files["README.md"] = (f"# {row['name']}\n\n"
                          f"[Source](connectors/{slug}/) · [Manifest](connectors/{slug}/connector.json) · "
                          f"[Connection preview](connectors/{slug}/disclosure.json) · [Catalog](index.json)\n\n"
                          f"{starter_checks(slug, extensions)}"
                          "Keep the preview and synthetic fixtures in sync with the collector. "
                          "Document how to connect, verify a record and disconnect before sharing.\n\n"
                          "## Optional community submission\n\n"
                          "You can install this Hub locally or share your own releases. "
                          "The example registration grants no permission to publish.\n\n"
                          "To authorize distribution by PersonOS Hub under MIT, add your MIT `LICENSE` "
                          "beside this README and preserve attribution. For Python workers, include "
                          "the license notice in a declared Python file as well so it travels with the ZIP. "
                          f"Review `connectors/{slug}/PERSONOS.example.json` and rename it to `PERSONOS.json` "
                          "in the same directory. Commit your release, then "
                          "[apply for inclusion](https://github.com/2049lab/personos-hub/issues/new?template=publish.yml).\n").encode()
    root.mkdir(mode=0o700)
    for relative, data in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(data)
    replace(root / "index.json", catalog.catalog(root))


def update(root):
    # Regenerate from declared paths only. Validate every proposed manifest before replacing any.
    packages = safe_path(root / "connectors")
    pending = {}
    with TemporaryDirectory() as tmp:
        stage = Path(tmp).resolve()
        for directory in sorted(packages.iterdir()):
            if directory.is_symlink():
                raise ValueError("Linked package directory.")
            if not directory.is_dir():
                continue
            path = directory / "connector.json"
            row = catalog.manifest(path)
            files = row.get("runtime", {}).get("files", {})
            for relative in files:
                payload = read(root / relative, 2**20)
                dest = stage / relative
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(payload)
                files[relative] = sha256(payload).hexdigest()
            dest = stage / path.relative_to(root)
            dest.parent.mkdir(parents=True, exist_ok=True)
            if files and catalog.manifest(path) != row:
                pending[path] = encode(row)
            dest.write_bytes(pending.get(path) or read(path, 65536))
            preview = directory / "disclosure.json"
            if preview.exists() or preview.is_symlink():
                dest.with_name(preview.name).write_bytes(read(preview, 4096))
        for registration in catalog.listing_files(root):
            dest = stage / "listings" / registration.name
            dest.parent.mkdir(exist_ok=True)
            dest.write_bytes(read(registration, 4096))
        index = catalog.catalog(stage, source=root)
    target = root / "index.json"
    if target.is_symlink() or (target.exists() and (not target.is_file() or target.stat().st_nlink != 1)):
        raise ValueError("Refusing to replace a linked or invalid index.")
    for path, data in pending.items():
        replace(path, data)
    replace(target, index)


def check(root):
    data = catalog.catalog(root)
    if read(root / "index.json") != data:
        raise ValueError("Stale index.json. Review the changes and run update.")
    index = json.loads(data)
    return {row["id"]: row for row in catalog.collectors(index)}


def pack(root, slug, output):
    output = safe_path(output or root / "dist")
    output.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=output) as tmp:
        built = package.build(root, Path(tmp), slug)
        target = output / built.name
        try:
            os.link(built, target)
        except FileExistsError:
            if read(target, 16 * 2**20) != built.read_bytes():
                raise ValueError("ZIP already exists with different bytes. Bump the version.") from None
    return target


def fixture(path):
    try:
        return publish.batch(read(path))[0]
    except ValueError:
        raise ValueError("Invalid fixture. Check the six fields, timestamps and replay identities.") from None


def test_worker(root, row):
    if row.get("runtime", {}).get("type") != "python-worker-v1" or "selected-files" not in row["permissions"]:
        raise ValueError("The fixture runner supports selected-file workers only.")
    slug = row["id"]
    files = row["runtime"]["files"]
    if catalog.scope_marker(files) == "directory_scope.py":
        raise ValueError("This worker requires a selected directory. Test it with a temporary directory.")
    if {f"connectors/{slug}/collect.py", f"connectors/{slug}/repository_scope.py"} <= files.keys():
        raise ValueError("This worker requires selected repositories. Test it with temporary Git repositories.")
    folder = root / "fixtures" / slug
    expected = fixture(folder / "expected.posfeed")
    with TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        for name, data in catalog.payload(root, row).items():
            (work / Path(name).name).write_bytes(data)
        source = work / "input.json"
        source.write_bytes(read(folder / "input.json"))
        for attempt in ("first", "replay", "denied"):
            if attempt == "denied":
                # Match the selected-file case in tests/test_worker_contract.py.
                source.unlink()
            output = work / f"out-{attempt}"
            output.mkdir()
            request = dict(id=slug, account="demo", input=str(source), output=str(output))
            result = subprocess.run([sys.executable, "-IB", str(work / "collect.py")],
                                    cwd=output, input=encode(request), timeout=30,
                                    env={"HOME": str(work), "PATH": os.defpath},
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            emitted = list(output.glob("*.posfeed"))
            if attempt == "denied":
                if result.returncode != 1 or emitted:
                    raise ValueError("For missing input, exit with status 1 and publish no .posfeed files.")
            elif (result.returncode or len(emitted) != 1 or emitted[0].name.startswith(".")
                  or fixture(emitted[0]) != expected):
                raise ValueError(f"Worker {attempt} failed or output differs from expected.posfeed.")
    return len(expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("init", "check", "update", "pack", "fixture", "test"):
        sub = commands.add_parser(command, allow_abbrev=False)
        sub.add_argument("path", type=Path, metavar="FILE" if command == "fixture" else "HUB")
        if command in ("init", "pack", "test"):
            sub.add_argument("slug", metavar="ID")
        if command == "init":
            sub.add_argument("--extensions", nargs="+", help="Create a declarative profile, e.g. csv tsv")
        elif command == "pack":
            sub.add_argument("--output", type=Path)
        elif command == "test":
            sub.add_argument("--trust-worker", action="store_true", required=True,
                             help="Run reviewed code with full user permissions for first read, replay and missing input.")
    args = parser.parse_args()
    try:
        root = safe_path(args.path)
        if args.command == "init":
            init(root, args.slug, args.extensions)
            print("init OK. See the new project's README.md for sample checks.")
            return
        elif args.command == "update":
            update(root)
        elif args.command == "fixture":
            print(f"Verified {len(fixture(root))} fixture record(s).")
            return
        else:
            rows = check(root)
            if args.command in ("pack", "test") and args.slug not in rows:
                raise ValueError("No such connector.")
            if args.command == "pack":
                print(pack(root, args.slug, args.output))
                return
            if args.command == "test":
                count = test_worker(root, rows[args.slug])
                unit = "record" if count == 1 else "records"
                print(f"PASS {args.slug}, {count} synthetic {unit}, stable replay and no feed for missing input")
                return
        print(f"{args.command} OK")
    except (OSError, ValueError, RecursionError, RuntimeError, subprocess.TimeoutExpired) as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
