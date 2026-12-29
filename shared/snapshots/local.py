"""Turn a completed local chat export into replayable PersonOS feeds. See local.md."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import UTC, datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish

MAX_INPUT = 128 * 1024 * 1024
MAX_ROWS = 2000
SOURCES = ("telegram", "slack", "discord", "whatsapp", "chatgpt", "claude")


class ExportError(ValueError):
    """Fixed error text is safe to send to a scheduler."""


def read_file(folder, name, limit):
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ExportError("Select an ordinary file without links.")
        if not 0 < info.st_size <= limit:
            raise ExportError("Empty or oversized file. Split large exports before collection.")
        data = stream.read(info.st_size + 1)
        after = os.stat(name, dir_fd=folder, follow_symlinks=False)
        if (len(data) != info.st_size or not os.path.samestat(info, after)
                or info.st_mtime_ns != after.st_mtime_ns or info.st_ctime_ns != after.st_ctime_ns):
            raise ExportError("File changed during collection. Retry after export finishes.")
        return data


def read_export(path, *, binary=False):
    # Keep directory descriptors pinned and never follow links in a scheduled input path.
    path = path.absolute()
    if sys.platform == "darwin" and path.parts[1:2] in (("tmp",), ("var",)):
        path = Path("/private", *path.parts[1:])
    flags = os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW
    folder = os.open("/", flags)
    try:
        for part in path.parts[1:-1]:
            child = os.open(part, flags, dir_fd=folder)
            os.close(folder)
            folder = child
        data = read_file(folder, path.name, MAX_INPUT)
        return data if binary else data.decode("utf-8-sig")
    finally:
        os.close(folder)


def key(value):
    if type(value) not in (int, str) or not str(value).strip():
        raise ExportError("Missing conversation or message identifier.")
    return str(value)


def array(items):
    if not isinstance(items, list):
        raise ExportError("Expected a list in the chat export.")
    return items


def label(value, fallback):
    text = "".join(c for c in " ".join((value or "").split()) if c.isprintable())
    if not text:
        return fallback
    return text.encode()[:500].decode(errors="ignore") + "…" if len(text.encode()) > 512 else text


def epoch(value):
    if isinstance(value, bool):
        raise ExportError("Invalid message timestamp.")
    return datetime.fromtimestamp(float(value), UTC)


def message(chat, identifier, when, title, sender, text):
    if not isinstance(text, str) or not text.strip():
        raise ExportError("Expected a nonempty message.")
    if when.tzinfo is None:
        raise ExportError("Missing message time zone.")
    identity = json.dumps([key(chat), key(identifier)], separators=(",", ":")).encode()
    return dict(id=sha256(identity).hexdigest(), title=label(title, "Chat"),
                text=label(sender, "Unknown") + ": " + text.strip(),
                timestamp=when.astimezone(UTC).isoformat(timespec="seconds"))


def telegram(data):
    chats = data["chats"]["list"] if "chats" in data else [data]
    for chat in array(chats):
        if chat.get("type") == "verification_codes":
            continue
        room = (chat.get("type") or "chat") + "/" + key(chat["id"])
        for m in array(chat["messages"]):
            if m["type"] != "message":
                continue
            body = m["text"]
            if isinstance(body, list):
                body = "".join(part if isinstance(part, str) else part["text"] for part in body)
            if body.strip():
                yield message(room, m["id"], epoch(m["date_unixtime"]), chat.get("name") or "Telegram",
                              m.get("from") or m.get("actor"), body)


def slack(data, chat):
    # Export edit logs include previous text. Only project the latest visible version.
    current = {}
    for m in array(data):
        kind = m.get("subtype")
        if m["type"] != "message" or kind not in (None, "me_message", "file_share", "thread_broadcast",
                                                  "message_changed", "message_deleted"):
            continue
        if m.get("bot_id"):
            continue
        ts = key(m["ts"])
        target = key(m["original_ts"]) if kind in ("message_changed", "message_deleted") else ts
        if not all(re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,6})?", t) for t in (ts, target)):
            raise ExportError("Invalid Slack timestamp.")
        if target in current and float(ts) < float(current[target]["ts"]):
            continue
        current[target] = m
    for ts, m in current.items():
        if m.get("subtype") == "message_deleted" or m.get("hidden") or not m.get("text", "").strip():
            continue
        yield message(chat, ts, epoch(ts), chat, m["user"], m["text"])


def discord(data):
    room = data["channel"]
    for m in array(data["messages"]):
        if m["type"] not in ("Default", "Reply"):
            continue
        author = m["author"]
        if author.get("isBot") or not m["content"].strip():
            continue
        yield message(room["id"], m["id"], datetime.fromisoformat(m["timestamp"]), room.get("name"),
                      author.get("nickname") or author.get("name"), m["content"])


def selected_branch(conversation):
    nodes = conversation["mapping"]
    current = conversation["current_node"]
    seen, branch = set(), []
    while current is not None:
        if current in seen or current not in nodes:
            raise ExportError("Broken or cyclic ChatGPT conversation branch.")
        seen.add(current)
        node = nodes[current]
        if node.get("message"):
            branch.append((current, node["message"]))
        current = node.get("parent")
    return reversed(branch)


def chatgpt(data):
    for chat in array(data):
        room = chat.get("conversation_id") or chat["id"]
        for node, m in selected_branch(chat):
            role = m["author"]["role"]
            if (role not in ("user", "assistant") or m.get("recipient") not in (None, "all")
                    or m.get("channel") not in (None, "final")
                    or (m.get("metadata") or {}).get("is_visually_hidden_from_conversation")):
                continue
            content = m["content"]
            if content["content_type"] not in ("text", "multimodal_text"):
                continue
            parts = []
            for part in array(content["parts"]):
                if isinstance(part, str):
                    parts.append(part)
                elif isinstance(part, dict) and part.get("content_type") == "audio_transcription":
                    parts.append(part["text"])
            text = "\n".join(parts)
            if text.strip():
                when = epoch(m.get("create_time") or chat["create_time"])
                yield message(room, m.get("id") or node, when, chat.get("title") or "ChatGPT", role, text)


def claude(data):
    for chat in array(data):
        for m in array(chat["chat_messages"]):
            if m["sender"] not in ("human", "assistant") or m.get("is_hidden") or m.get("is_deleted"):
                continue
            if m.get("content"):
                body = "\n".join(b["text"] for b in array(m["content"]) if b["type"] == "text")
            else:
                body = m.get("text", "")
            if body.strip():
                yield message(chat["uuid"], m["uuid"], datetime.fromisoformat(m["created_at"]),
                              chat.get("name") or "Claude", m["sender"], body)


# iOS brackets its timestamp. Android separates timestamp and sender with a dash.
HEADER = re.compile(
    r"^\[?(\d{1,4}[/.-]\d{1,2}[/.-]\d{1,4}),?\s+(\d{1,2}):(\d{2})(?::(\d{2}))?"
    r"\s*([ap]m)?(?:\]\s*|\s+[-–]\s+)(.*)$", re.I)
DIRECTION = str.maketrans("", "", "\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")
MEDIA = re.compile(r"^(?:<media omitted>|<attached: .*>|(?:image|video|audio|document|sticker|gif|contact card) omitted)$", re.I)


def local_time(header, zone, order):
    date, hour, minute, second, suffix, _ = header.groups()
    parts = re.split(r"[/.-]", date)
    fields = dict(zip("ymd" if len(parts[0]) == 4 else order, parts, strict=True))
    if len(fields["y"]) not in (2, 4):
        raise ExportError("Check the WhatsApp date order.")
    year = int(fields["y"]) + (2000 if len(fields["y"]) == 2 else 0)
    hour = int(hour)
    if suffix:
        if not 1 <= hour <= 12:
            raise ExportError("Invalid 12-hour clock time.")
        hour = hour % 12 + (12 if suffix.lower() == "pm" else 0)
    when = datetime(year, int(fields["m"]), int(fields["d"]), hour, int(minute), int(second or 0), tzinfo=zone)
    if when.utcoffset() != when.replace(fold=1).utcoffset():
        raise ExportError("Ambiguous or nonexistent WhatsApp clock time. Check the time zone.")
    return when


def whatsapp(data, chat, timezone, date_order):
    if not timezone or date_order not in ("mdy", "dmy", "ymd"):
        raise ExportError("Choose a WhatsApp --timezone and --date-order.")
    zone = ZoneInfo(timezone)
    counts = Counter()
    pending = None
    lines = []

    def emit():
        when, sender = pending
        body = "\n".join(lines).strip()
        if body and not MEDIA.fullmatch(body):
            identity = (when.timestamp(), sender)
            counts[identity] += 1
            # A TXT export has no message IDs. Distinguish repeated same-second sends.
            yield message(chat, json.dumps([*identity, counts[identity]]), when, chat, sender, body)

    for line in data.splitlines():
        header = HEADER.match(line.translate(DIRECTION))
        if header:
            if pending:
                yield from emit()
            when = local_time(header, zone, date_order)
            sender, sep, text = header[6].partition(": ")
            pending = (when, sender) if sep and sender.strip() else None
            lines = [text]
        elif pending:
            lines.append(line)
    if pending:
        yield from emit()


def collect(source, path, account, *, chat=None, timezone=None, date_order="dmy"):
    """Read one explicitly selected export. No directory discovery, media loading or network."""
    path = Path(path)
    raw = read_export(path)
    if source == "whatsapp":
        records = whatsapp(raw, chat or path.stem, timezone, date_order)
    else:
        data = json.loads(raw, object_pairs_hook=publish.unique_fields)
        records = (slack(data, chat or path.stem) if source == "slack" else
                   {"telegram": telegram, "discord": discord, "chatgpt": chatgpt, "claude": claude}[source](data))
    del raw
    return snapshot(source, account, records)


def snapshot(source, account, records):
    rows, seen = [], set()
    for row in records:
        if row["id"] in seen:
            raise ExportError("Duplicate record in export.")
        seen.add(row["id"])
        row.update(source=source, account=account)
        rows.append(row)
    if not rows:
        raise ExportError("No supported records found. Previous snapshot kept.")
    return rows


def pages(rows):
    """Split on record boundaries using encoded UTF-8 byte lengths."""
    batch, size = [], 2
    for row in rows:
        payload = json.dumps(row, ensure_ascii=False, separators=(",", ":")).encode()
        if len(batch) == MAX_ROWS or size + bool(batch) + len(payload) > publish.MAX_BYTES:
            if not batch:
                raise ExportError("Message exceeds the feed size limit.")
            yield b"[" + b",".join(batch) + b"]"
            batch, size = [], 2
        size += bool(batch) + len(payload)
        batch.append(payload)
    if batch:
        yield b"[" + b",".join(batch) + b"]"


def store(output, folder, stage, rows):
    """Stage every page before touching the current files. Only retire pages we published."""
    def part(index):
        return output.name if index == 0 else f"{output.stem}-{index + 1:04d}.posfeed"

    manifest = "." + output.name + ".parts"
    owner = sha256(json.dumps([rows[0]["source"], rows[0]["account"]]).encode()).hexdigest()
    try:
        previous = json.loads(read_file(folder, manifest, publish.MAX_BYTES))
    except FileNotFoundError:
        previous = {"owner": owner, "hashes": []}
    if previous["owner"] != owner:
        raise ExportError("This snapshot belongs to a different account or source.")
    old = array(previous["hashes"])
    hashes = []
    for index, payload in enumerate(pages(rows)):
        publish.publish(stage / part(index), payload)
        hashes.append(sha256(payload).hexdigest())
    # Check ownership of *all* destinations before the first replace, including surplus pages.
    changes = []
    for index in range(max(len(old), len(hashes))):
        name = part(index)
        try:
            actual = sha256(read_file(folder, name, publish.MAX_BYTES)).hexdigest()
        except FileNotFoundError:
            actual = None
        target = hashes[index] if index < len(hashes) else None
        if actual == target:
            continue
        if actual and (index >= len(old) or actual != old[index]):
            raise ExportError("Output conflict. Choose a dedicated, unmodified filename.")
        changes.append((name, target))
    if changes or old != hashes:
        with (stage / "receipt").open("xb") as handle:
            os.fchmod(handle.fileno(), 0o600)
            handle.write(json.dumps(dict(owner=owner, hashes=hashes)).encode())
            handle.flush()
            os.fsync(handle.fileno())
        for name, target in changes:
            if target is None:
                os.unlink(name, dir_fd=folder)
            else:
                os.replace(stage / name, name, dst_dir_fd=folder)
        os.replace(stage / "receipt", manifest, dst_dir_fd=folder)
    return len(rows), len(hashes)


def publish_snapshot(output, read_rows):
    output = Path(output)
    if output.suffix != ".posfeed" or output.name.startswith("."):
        raise ExportError("Choose a visible .posfeed filename.")
    folder = publish.open_folder(output.parent)
    try:
        rows = read_rows()
        with TemporaryDirectory(prefix=".local-", dir=output.parent) as temp:
            return store(output, folder, Path(temp), rows)
    finally:
        os.close(folder)


def export(source, path, output, account, **options):
    return publish_snapshot(output, lambda: collect(source, path, account, **options))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=SOURCES)
    parser.add_argument("input", type=Path, help="A finished JSON or WhatsApp TXT export")
    parser.add_argument("output", type=Path, help="A fresh .posfeed basename in a dedicated folder")
    parser.add_argument("--account", required=True, help="Stable, opaque account label")
    parser.add_argument("--chat", help="Stable chat label for Slack and WhatsApp (default: input stem)")
    parser.add_argument("--timezone", help="IANA zone of the WhatsApp export, e.g. Asia/Shanghai")
    parser.add_argument("--date-order", choices=("dmy", "mdy", "ymd"), default="dmy")
    args = parser.parse_args()
    try:
        count, files = export(args.source, args.input, args.output, args.account, chat=args.chat,
                              timezone=args.timezone, date_order=args.date_order)
    except (ExportError, publish.FeedError) as exc:
        sys.exit(str(exc))
    except OSError:
        sys.exit("Cannot access export or destination. Check permissions, paths and links.")
    except (ValueError, TypeError, LookupError, AttributeError, OverflowError, RecursionError):
        sys.exit("Invalid export, timestamp or time zone. Check the selected format and date order.")
    print(f"Published {count} messages in {files} file(s).")


if __name__ == "__main__":
    main()
