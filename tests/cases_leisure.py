"""Synthetic requests from personal listening, collection and chess accounts."""


def cases():
    return {
        "listenbrainz": dict(job={}, expected=["Lantern Waltz", "River Quartet"], replies=[
            ("api.listenbrainz.org", "GET /1/validate-token", dict(valid=True, user_name="River Finch")),
            ("api.listenbrainz.org", "GET /1/user/River%20Finch/listens?count=50", dict(payload=dict(
                count=1, listens=[dict(listened_at=1767225600, user_name="River Finch",
                                       recording_msid="00000000-0000-0000-0000-000000000001",
                                       track_metadata=dict(track_name="Lantern Waltz", artist_name="River Quartet",
                                                           release_name="Garden Suite"))]))),
        ]),
        "bangumi": dict(job={}, expected=["Moss Garden", "In progress", "8/10"], replies=[
            ("api.bgm.tv", "GET /v0/me", dict(id=121, username="fern_sky")),
            ("api.bgm.tv", "GET /v0/users/fern_sky/collections?limit=50&offset=0", dict(
                total=1, limit=50, offset=0, data=[
                    dict(subject_id=123, subject_type=2, type=3, rate=8, ep_status=5, vol_status=0,
                         private=False, updated_at="2026-01-01T08:00:00.125+08:00",
                         subject=dict(id=123, type=2, name="Moss Garden", name_cn="")),
                ])),
        ]),
        "lichess": dict(job={}, expected=["Solved", "endgame", "1500"], replies=[
            ("lichess.org", "GET /api/account", dict(id="silverrook")),
            ("lichess.org", "GET /api/puzzle/activity?max=50", dict(
                date=1767225600001, win=True, puzzle=dict(id="aA5b9", rating=1500, themes=["endgame", "fork"]))),
        ]),
    }
