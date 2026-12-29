"""Synthetic service responses and a tiny native Obsidian vault for package replay."""
import time


def cases():
    now = int(time.time() * 1000) - 60000
    deck = "Field::Astronomy"
    info = dict(cardId=31, deckName=deck, fields={
        "Front": dict(order=0, value="<b>Nearest star</b>"),
        "Back": dict(order=1, value="The Sun [sound:fixture.mp3]"),
    })
    history = {"31": [dict(id=now, ease=3, time=2400, type=1)]}
    profile, decks = "Learner", {deck: 23}
    anki = [("127.0.0.1:8765", "POST /", dict(error=None, result=value))
            for value in (profile, decks, [31], [info], history, profile, decks)]

    common = dict(deleted_time=0, encryption_applied=0, is_shared=0, share_id="")
    folder = dict(id="a" * 32, title="Ecology", **common)
    note = dict(id="b" * 32, title="Pond", parent_id=folder["id"], body="Count water lilies",
                updated_time=now, is_todo=1, todo_due=0, todo_completed=now,
                is_locked=0, is_conflict=0, markup_language=1, **common)
    joplin = [("127.0.0.1:41184", "GET /ping", "JoplinClipperServer"),
              ("127.0.0.1:41184", "GET /folders?", dict(items=[folder], has_more=False)),
              ("127.0.0.1:41184", f"GET /folders/{folder['id']}/notes?", dict(items=[note], has_more=False))]

    book = dict(name="Birds", id="20251213141516-synbook", closed=False)
    doc = dict(id="20251214151617-testdoc", box=book["id"], content="Nesting", updated="20251215161718")
    siyuan = [("127.0.0.1:6806", "POST /api/" + route, dict(code=0, data=value))
              for route, value in [("notebook/lsNotebooks", dict(notebooks=[book])),
                                   ("query/sql", [doc]),
                                   ("block/getBlockKramdown", dict(id=doc["id"], kramdown="- [ ] Check birdhouse")),
                                   ("query/sql", [doc.copy()])]]
    vault = {".obsidian/ignored.md": b"Private configuration", "Sky/Plan.md": b"---\ntags: [sky]\n---\n- [ ] [[Comet]]"}
    return {
        "anki": dict(job=dict(account=deck, token=""), replies=anki, expected=["Nearest star", "The Sun", "Good"]),
        "joplin": dict(job=dict(account=folder["title"]), replies=joplin, expected=["[x] Pond", "Count water lilies"]),
        "siyuan": dict(job=dict(account=book["name"]), replies=siyuan, expected=["Nesting", "Check birdhouse"]),
        "obsidian": dict(job=dict(account="local"), directory=vault, expected=["Sky/Plan", "tags: [sky]", "- [ ] [[Comet]]"]),
    }
