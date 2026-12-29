"""Mock one active and one archived owner-only listing on a prefixed linkding instance."""
from datetime import datetime, timedelta, timezone


def cases():
    modified = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    bookmark = dict(id=123, url="https://garden.example.invalid/private?excluded=1", title="Garden journal",
                    description="excluded description", notes="excluded notes", tag_names=["excluded tag"],
                    is_archived=False, unread=True, shared=False, date_modified=modified)
    archived = dict(bookmark, id=124, title="Orchard guide", is_archived=True, unread=False)
    host = "bookmarks.example.invalid"
    return {
        "linkding": dict(job=dict(account="https://bookmarks.example.invalid/library#gardener"),
                         replies=[
                             (host, "GET /library/api/bookmarks/?limit=100&offset=0&modified_since=",
                              dict(count=1, results=[bookmark], next=None, previous=None)),
                             (host, "GET /library/api/bookmarks/archived/?limit=100&offset=0&modified_since=",
                              dict(count=1, results=[archived], next=None, previous=None)),
                         ], expected=["Garden journal", "Orchard guide", "待读", "已归档"]),
    }
