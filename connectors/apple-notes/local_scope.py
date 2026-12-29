"""Read direct, unlocked, private notes from exactly one Apple Notes folder."""
from __future__ import annotations

SOURCE = "apple-notes"

# Only folder metadata is used for selection. Never fetch a note's property bag,
# which includes its HTML, or its name, which can expose a locked note's title.
SCRIPT = r"""
function readFolder(app, selection) {
    const byID = selection.startsWith("x-coredata://");
    const folders = app.folders().filter(f => byID ? f.id() === selection :
                                          f.name().normalize("NFC") === selection);
    if (folders.length !== 1) throw Error("Select a unique folder");
    const folder = folders[0], owner = folder.id();
    const accounts = app.accounts().map(a => a.id());

    function verifyFolder() {
        if (folder.id() !== owner || (!byID && folder.name().normalize("NFC") !== selection))
            throw Error("Folder changed");
        let current = folder;
        for (let depth = 0; depth < 32; depth++) {
            if (current.shared() !== false) throw Error("Not private");
            current = current.container();
            if (accounts.includes(current.id())) return;
        }
        throw Error("Cannot verify folder");
    }
    function allowed(note) {
        return note.container().id() === owner && note.shared() === false &&
               note.passwordProtected() === false;
    }

    verifyFolder();
    const notes = folder.notes();
    if (notes.length > 2000) throw Error("Choose a smaller folder");
    const recent = notes.filter(allowed).map(note => ({
        note, id: note.id(), modified: note.modificationDate().toISOString()
    })).sort((a, b) => b.modified.localeCompare(a.modified) || a.id.localeCompare(b.id));
    const items = [];
    for (const entry of recent.slice(0, 50)) {
        const note = entry.note;
        if (note.id() !== entry.id || !allowed(note)) throw Error("Note changed");
        const text = note.plaintext().slice(0, 32768);
        if (note.id() !== entry.id || !allowed(note) ||
            note.modificationDate().toISOString() !== entry.modified) throw Error("Note changed");
        if (text.trim()) items.push({id: entry.id, modified: entry.modified, text,
                                     title: text.trim().split(/[\r\n]/, 1)[0].slice(0, 512)});
    }
    verifyFolder();
    return {owner, items};
}
function run(argv) {
    return JSON.stringify(readFolder(Application("com.apple.Notes"), argv[0]));
}
"""


def read(scope, invoke):
    data = invoke(["/usr/bin/osascript", "-l", "JavaScript", "-", scope], SCRIPT)
    if scope.startswith("x-coredata://") and data["owner"] != scope:
        raise ValueError("Selected folder changed.")
    return data["owner"], data["items"]
