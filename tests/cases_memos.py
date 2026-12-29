"""Synthetic personal Memos responses for the installed worker."""
from datetime import datetime, timedelta, timezone


def cases():
    host = "memos.example.org"
    user = dict(user=dict(name="users/river", username="river", state="NORMAL"))
    stamp = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
    memo = dict(name="memos/test-note-A1", creator="users/river", content="# Garden\nPlant seedlings",
                updateTime=stamp, state="NORMAL", visibility="PRIVATE")
    more = dict(memo, name="memos/test-note-B2", content="Check soil tomorrow")
    return {
        "memos": dict(
            job=dict(account=f"https://{host}"),
            expected=["Plant seedlings", "Check soil tomorrow"],
            replies=[
                (host, "GET /api/auth/me", user),
                (host, "GET /api/memos?", dict(memos=[memo], nextPageToken="more")),
                (host, "GET /api/memos?", dict(memos=[more], nextPageToken="")),
                (host, "GET /api/auth/me", user),
            ],
        )
    }
