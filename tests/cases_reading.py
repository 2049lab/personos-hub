"""Synthetic personal libraries. Every URI points to a fixture or the expected HTTPS API."""
from __future__ import annotations


def cases():
    when = "2026-05-13T10:25:30.577+02:00"
    link = "https://journal.invalid/fieldwork?token=hidden#secret"
    return {
        "instapaper": dict(
            job={},
            replies=[
                ("www.instapaper.com", "GET /api/2/me", dict(id=123, username="hidden@example.invalid")),
                ("www.instapaper.com", "GET /api/2/bookmarks?section=home&limit=50", dict(bookmarks=[
                    dict(id=42, title="Reading weather maps", author="A. Sky", url=link, time=1778624100,
                         category=0, archived=False, folder_id=None, private_source=None,
                         progress=dict(percentage=0.42, timestamp=1778624400), description="hidden"),
                    dict(id=43, title="hidden", private_source="email", url=None),
                ])),
            ],
            expected=["Reading weather maps", "42.0%"],
        ),
        "zotero": dict(
            job={},
            replies=[
                ("api.zotero.org", "GET /keys/current",
                 dict(userID=123, username="hidden", access=dict(user=dict(library=True)))),
                ("api.zotero.org", "GET /users/123/items/top?itemType=", [
                    dict(key="B72LPB4D", library=dict(type="user", id=123), meta=dict(creatorSummary="Chen"),
                         data=dict(key="B72LPB4D", itemType="journalArticle", title="Urban microclimates",
                                   dateModified=when, abstractNote="Canopy cooling", DOI="10.123/fiction",
                                   tags=[dict(tag="shade")], extra="hidden")),
                    dict(library=dict(type="user", id=123), data=dict(itemType="note", note="hidden")),
                ]),
            ],
            expected=["Urban microclimates", "Canopy cooling", "#shade"],
        ),
        "miniflux": dict(
            job={},
            replies=[
                ("reader.miniflux.app", "GET /v1/me", dict(id=123, username="hidden")),
                ("reader.miniflux.app", "GET /v1/entries?starred=true&order=changed_at&direction=desc&limit=50",
                 dict(entries=[
                     dict(id=43, user_id=123, starred=True, status="read", changed_at=when, title="A seed library",
                          url=link, content="hidden", feed=dict(title="The garden desk", user_id=123, feed_url="hidden")),
                     dict(id=44, user_id=123, starred=False, title="hidden"),
                 ])),
            ],
            expected=["A seed library", "The garden desk"],
        ),
        "karakeep": dict(
            job={},
            replies=[
                ("cloud.karakeep.com", "GET /api/v1/users/me", dict(id="owner1", email="hidden@example.invalid")),
                ("cloud.karakeep.com", "GET /api/v1/bookmarks?archived=false&sortOrder=desc&includeContent=false&limit=50",
                 dict(bookmarks=[
                     dict(id="book456", userId="owner1", createdAt=when, archived=False, title=None,
                          tags=[dict(name="gardens", attachedBy="human"), dict(name="hidden", attachedBy="ai")],
                          content=dict(type="link", title="Garden planning", url=link, htmlContent="hidden"), note="hidden"),
                     dict(id="note1", userId="owner1", archived=False, content=dict(type="text", text="hidden")),
                 ], nextCursor=None)),
            ],
            expected=["Garden planning", "#gardens"],
        ),
    }
