"""Only read the selected Things project's task titles, dates and status."""
from __future__ import annotations

import re

SOURCE = "things"

SCRIPT = r"""
function readProject(app, selection) {
    const project = app.projects.byId(selection);
    if (project.id() !== selection) throw Error("Missing project");
    const tasks = project.toDos();
    if (tasks.length > 2000) throw Error("Choose a smaller project");
    const recent = tasks.map(task => {
        if (task.project().id() !== selection) throw Error("Unexpected project");
        return {task, id: task.id(), modified: task.modificationDate().toISOString()};
    }).sort((a, b) => b.modified.localeCompare(a.modified) || a.id.localeCompare(b.id));
    const items = recent.slice(0, 100).map(entry => {
        const task = entry.task;
        if (task.id() !== entry.id || task.project().id() !== selection) throw Error("Task moved");
        const title = task.name().slice(0, 512), status = task.status();
        if (!["open", "completed", "canceled"].includes(status)) throw Error("Unknown status");
        let text = title + "\nThings · " + status;
        const due = task.dueDate();
        if (due) text += "\nDue " + [due.getFullYear(), String(due.getMonth() + 1).padStart(2, "0"),
                                      String(due.getDate()).padStart(2, "0")].join("-");
        if (status === "completed") {
            const completed = task.completionDate();
            if (completed) text += "\nCompleted " + completed.toISOString();
        }
        if (task.id() !== entry.id || task.project().id() !== selection ||
            task.modificationDate().toISOString() !== entry.modified) throw Error("Task changed");
        return {id: entry.id, modified: entry.modified, title, text};
    });
    if (project.id() !== selection) throw Error("Project changed");
    return {owner: selection, items};
}
function run(argv) {
    return JSON.stringify(readProject(Application("com.culturedcode.ThingsMac"), argv[0]));
}
"""


def read(scope, invoke):
    match = re.fullmatch(r"(?:things:///show\?id=)?([A-Za-z0-9_-]{8,128})", scope)
    if not match:
        raise ValueError("Expected a Things project link or ID.")
    project = match[1]
    data = invoke(["/usr/bin/osascript", "-l", "JavaScript", "-", project], SCRIPT)
    if data["owner"] != project:
        raise ValueError("Selected project changed.")
    return project, data["items"]
