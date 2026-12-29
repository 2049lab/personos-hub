"""Local Copilot CLI event streams and VS Code's saved workspace chat snapshots."""
from datetime import datetime, timezone
import json
import os
import re
import stat

from directory_scope import digest, directory, read, turn, visible

UUID = r"[a-fA-F0-9]{8}-(?:[a-fA-F0-9]{4}-){3}[a-fA-F0-9]{12}"
SESSION = re.compile(f"({UUID})(?:\\.(jsonl?))?")
FILE_LIMIT = 32 * 1024 * 1024
TOTAL_LIMIT = 64 * 1024 * 1024


def cli_turns(session, raw):
    started = False
    pending = None
    for line in raw.splitlines():
        if not line.strip():
            continue
        event = json.loads(line)
        kind, data = event.get("type"), event.get("data", {})
        if not isinstance(data, dict):
            continue
        if kind == "session.start":
            if started or data.get("sessionId") != session:
                raise ValueError("Session identity mismatch")
            if data.get("parentSessionId") or data.get("agentId"):
                return
            started = True
            continue
        if (not started or event.get("ephemeral") or event.get("agentId") or data.get("agentId")
                or data.get("parentToolCallId") or event.get("parentToolCallId")):
            continue
        if kind == "user.message":
            prompt = visible(data.get("content"))
            if data.get("source") not in (None, "", "user") or data.get("agentAuthored"):
                continue
            identity = data.get("messageId") or event.get("id")
            if (not prompt or not identity or data.get("isAutopilotContinuation")
                    or data.get("parentAgentTaskId") or data.get("actorLogin")):
                pending = None
            else:
                pending = (identity, prompt)
        elif kind in ("abort", "session.error", "session.shutdown"):
            pending = None
        elif kind == "assistant.message" and pending and not data.get("toolRequests"):
            identity, prompt = pending
            if data.get("originatingMessageId", identity) != identity:
                continue
            if data.get("phase") in ("commentary", "analysis") or (data.get("chunkCount") or 0) > 1:
                continue
            pending = None
            yield turn(digest("copilot", session, identity), event["timestamp"], prompt, data.get("content"))


def patch(state, op):
    """Replay one workspace chat journal edit without evaluating any recorded command."""
    kind = op["kind"]
    if kind == 0:
        return op["v"]
    path = op.get("k")
    if not isinstance(path, list) or not path or len(path) > 64:
        raise ValueError("Invalid edit path")
    if path[0] not in ("requests", "sessionId"):
        return state
    if not all(isinstance(key, str) or (type(key) is int and key >= 0) for key in path):
        raise ValueError("Invalid edit key")
    obj = state
    for key in path[:-1]:
        obj = obj[key]
    key = path[-1]
    if kind == 1:
        obj[key] = op.get("v")
    elif kind == 2:
        target, additions = obj[key], op.get("v", [])
        if not isinstance(target, list) or not isinstance(additions, list):
            raise ValueError("Invalid array edit")
        offset = op.get("i", len(target))
        if type(offset) is not int or not 0 <= offset <= len(target):
            raise ValueError("Invalid array index")
        target[offset:] = additions
    elif kind == 3:
        del obj[key]
    else:
        raise ValueError("Unsupported edit")
    return state


def vscode_turns(session, extension, raw):
    if extension == "json":
        state = json.loads(raw)
    else:
        state = {}
        for line in raw.splitlines():
            if line.strip():
                state = patch(state, json.loads(line))
    if not state:
        return
    if state.get("sessionId", session) != session:
        raise ValueError("Workspace session identity mismatch")
    for item in state.get("requests", []):
        if not item.get("requestId") or item.get("isHidden") or item.get("isCanceled"):
            continue
        agent = item.get("agent") or {}
        extension_id = agent.get("extensionId")
        if isinstance(extension_id, dict):
            extension_id = extension_id.get("value")
        if str(extension_id).lower() not in {"github.copilot-chat", "github.copilot"}:
            continue
        prompt = (item.get("message") or {}).get("text")
        pieces = []
        for part in item.get("response") or ():
            if (not isinstance(part, dict) or part.get("kind") not in (None, "", "markdownContent")
                    or part.get("subAgentInvocationId") or part.get("subagentInvocationId")
                    or part.get("toolCallId")):
                continue
            text = visible(part.get("value"))
            if text:
                pieces.append(text)
        if pieces and type(item.get("timestamp")) in (int, float):
            date = datetime.fromtimestamp(item["timestamp"] / 1000, timezone.utc)
            yield turn(digest("vscode-copilot", session, item["requestId"]), date, prompt, "\n\n".join(pieces))


def candidates(folder):
    choices = {}
    for name in os.listdir(folder):
        match = SESSION.fullmatch(name)
        if not match:
            continue
        session, extension = match.groups()
        if extension:
            info = os.stat(name, dir_fd=folder, follow_symlinks=False)
        else:
            with directory(name, folder) as child:
                try:
                    info = os.stat("events.jsonl", dir_fd=child, follow_symlinks=False)
                except FileNotFoundError:
                    continue
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("Invalid session file")
        if not 0 < info.st_size <= FILE_LIMIT:
            continue
        key = (session, bool(extension))
        entry = (info.st_mtime_ns, name, session, extension, info.st_size)
        if key not in choices or entry > choices[key]:
            choices[key] = entry
    return sorted(choices.values(), reverse=True)[:128]


def turns(folder, source):
    remaining = TOTAL_LIMIT
    for _, name, session, extension, size in candidates(folder):
        if size > remaining:
            continue
        remaining -= size
        if extension:
            raw = read(folder, name, size)
            yield from vscode_turns(session, extension, raw)
        else:
            with directory(name, folder) as child:
                raw = read(child, "events.jsonl", size)
            yield from cli_turns(session, raw)
