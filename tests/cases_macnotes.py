"""Synthetic responses for three offline Mac readers. Never run a real app."""
from __future__ import annotations


def cases():
    stamp = "2026-02-17T03:04:05.000Z"
    project = "p7SeedGarden"
    return {
        "apple-notes": dict(
            job=dict(account="Orchard"),
            cli=[("osascript Orchard", dict(owner="x-coredata://test/Folder/p12", items=[
                dict(id="x-coredata://test/Note/p17", modified=stamp,
                     title="Seed trays", text="Seed trays\nRotate seedlings after lunch")]))],
            expected="Rotate seedlings after lunch"),
        "things": dict(
            job=dict(account="things:///show?id=" + project),
            cli=[("osascript " + project, dict(owner=project, items=[
                dict(id="f25fixture", modified=stamp, title="Buy pots", text="Buy pots\nThings · completed")]))],
            expected=["Buy pots", "Things · completed"]),
        "bear": dict(
            job=dict(account="#garden"),
            cli=[("bearcli search !#garden -@locked --format json --limit 30 --fields all,content", [
                dict(id="n12fixture", modified=stamp, title="Seed count", tags=["garden"],
                     content="# Seed count\nThirty carrot seeds #garden", encrypted=False)])],
            expected="Thirty carrot seeds"),
    }
