"""Synthetic Audiobookshelf listening data for the isolated ZIP replay."""
import time


def cases():
    before = int(time.time() - 3600) * 1000
    listener = dict(id="listener_1", type="user", isActive=True, isLocked=False,
                    email="private@example.invalid", bookmarks=[{"title": "Private bookmark"}])
    first = dict(id="play_1", userId=listener["id"], mediaType="book", displayTitle="Coastal paths",
                 startedAt=before, updatedAt=before + 95000, timeListening=95, duration=8201,
                 currentTime=980, deviceInfo={"ipAddress": "192.0.2.12"})
    second = dict(id="play_2", userId=listener["id"], mediaType="podcast", displayTitle="Birdsong",
                  mediaMetadata={"title": "Field notes", "description": "Private description"},
                  startedAt=before - 900000, updatedAt=before - 850000, timeListening="48.5")
    page = dict(total=2, numPages=1, page=0, itemsPerPage=50, sessions=[first, second])
    host = "listen.example.org:8443"
    return {
        "audiobookshelf": dict(
            job=dict(account="https://" + host + "/abs"),
            replies=[(host, "GET /abs/api/me", listener),
                     (host, "GET /abs/api/me/listening-sessions?itemsPerPage=50&page=0", page),
                     (host, "GET /abs/api/me", listener.copy())],
            expected=["Coastal paths", "95 seconds", "Field notes · Birdsong", "48.5 seconds"]),
    }
