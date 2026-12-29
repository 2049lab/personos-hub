"""Offline synthetic turns. All IDs, prompts, replies and marker files are test data."""
import json

SESSION = "ef54123c-799d-4a53-ba05-6b02c4d2e964"
OTHER = "d7e411c7-304d-49e2-b77b-159a6bb640ab"
STAMP = "2026-02-03T05:40:12Z"


def lines(*events):
    return b"".join(json.dumps(e).encode() + b"\n" for e in events)


def event(kind, eid, **data):
    return dict(type=kind, id=eid, data=data, timestamp=STAMP)


def vscode():
    request = dict(requestId="accepted", message=dict(text="Why does the garden flood?"),
                   response=[dict(kind="thinking", value="not-for-sharing"),
                             dict(kind="toolInvocation", value="not-for-sharing")],
                   timestamp=1760000000000, agent=dict(extensionId=dict(value="GitHub.copilot-chat")))
    return dict(sessionId=OTHER, requests=[request])


def cases():
    result = {}
    for slug in ("cursor", "trae"):
        parent = f".personos-{slug}-v1/"
        saved = dict(prompt="When to plant radishes?", answer=f"{slug} test reply", timestamp=STAMP)
        result[slug] = dict(job=dict(account="local"), directory={
            parent + "active": slug.encode(),
            parent + "e" * 64 + ".json": json.dumps(saved).encode(),
            parent + "d" * 64 + ".pending": b"not-for-sharing",
        }, expected=[saved["prompt"], saved["answer"]])
    result["copilot"] = dict(job=dict(account="local"), directory={
        f"{SESSION}/events.jsonl": lines(
            event("session.start", "s1", sessionId=SESSION),
            event("user.message", "u1", content="How many tulips?", transformedContent="not-for-sharing"),
            event("assistant.message", "a1", content="not-for-sharing", toolRequests=[dict(name="read")]),
            event("assistant.turn_end", "te1"),
            event("tool.execution_complete", "t1", content="not-for-sharing"),
            event("assistant.message", "a2", content="Twelve tulips", reasoningText="not-for-sharing")),
        f"{OTHER}.jsonl": lines(
            dict(kind=0, v=vscode()),
            dict(kind=2, k=["requests", 0, "response"], v=[dict(value="Heavy rainfall")]))
    }, expected=["How many tulips?", "Twelve tulips", "Why does the garden flood?", "Heavy rainfall"])
    return result
