"""Host entry point. Read one reviewed job from stdin, then close without a background service."""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))


def collect(request):
    service = request["id"]
    folder = Path(request["output"])
    if not folder.is_absolute() or folder.is_symlink() or not folder.is_dir():
        raise ValueError("Invalid destination.")
    output = folder / (service + ".posfeed")
    if service in {"gmail", "googlecalendar"}:
        import google
        scope = "gmail" if service == "gmail" else "calendar"
        google.authorize(folder, scope, request["account"])
        google.export(folder, scope, 50)
    elif service in {"googledrive", "googletasks", "googlecontacts"}:
        import google_extra
        google_extra.export(service, folder, request["account"])
    elif service in {"github", "gitlab", "linear", "todoist", "notion", "asana", "clickup", "trello"}:
        import apps
        os.environ["PERSONOS_" + service.upper() + "_TOKEN"] = request["token"]
        if service == "trello":
            os.environ["PERSONOS_TRELLO_KEY"] = request["key"]
        apps.export(service, folder)
    elif service in {"spotify", "youtube", "chrome", "safari", "strava"}:
        import history
        history.export(service, Path(request["input"]), output, request["account"])
    elif service in {"telegram", "slack", "whatsapp", "discord", "chatgpt", "claude"}:
        import local
        local.export(service, Path(request["input"]), output, request["account"],
                     chat=request.get("chat"), timezone=request.get("timezone"),
                     date_order=request.get("date_order", "dmy"))
    else:
        raise ValueError("Unknown connector.")


if __name__ == "__main__":
    os.umask(0o077)
    try:
        collect(json.load(sys.stdin))
    except Exception:
        # No third-party diagnostics, record contents or credentials in host logs.
        sys.exit("The scheduled collection did not complete.")
