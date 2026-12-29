"""Two pages of fictional review counters for the staged ZIP test."""
from datetime import datetime, timedelta, timezone


HOST = "api.wanikani.com"
OWNER = "00000000-0000-4000-8000-000000000001"


def page(items, following=None):
    return dict(object="collection", pages=dict(next_url=following), data=items)


def statistic(key, kind, stamp):
    return dict(id=9000 + key, object="review_statistic", data_updated_at=stamp.isoformat(),
                data=dict(subject_id=key, subject_type=kind, hidden=False, meaning_correct=3,
                          meaning_incorrect=1, reading_correct=0, reading_incorrect=0))


def subject(key, kind, name):
    return dict(id=key, object=kind, data=dict(level=2, characters=name, hidden_at=None,
                                               meaning_mnemonic="excluded lesson"))


def cases():
    stamp = datetime.now(timezone.utc) - timedelta(hours=1)
    first = statistic(21, "kanji", stamp)
    first["data"].update(reading_correct=4, reading_incorrect=2)
    second = statistic(23, "radical", stamp - timedelta(hours=1))
    profile = dict(object="user", data=dict(id=OWNER, username="sample_learner",
                   subscription=dict(active=False, type="free", max_level_granted=3)))
    return {"wanikani": dict(job={}, replies=[
        (HOST, "GET /v2/user", profile),
        (HOST, "GET /v2/review_statistics?updated_after=",
         page([first], "https://api.wanikani.com/v2/review_statistics?page_after_id=9021")),
        (HOST, "GET /v2/review_statistics?updated_after=", page([second])),
        (HOST, "GET /v2/subjects?ids=21,23&levels=1,2,3&hidden=false",
         page([subject(23, "radical", None), subject(21, "kanji", "山")]))
    ], expected=["汉字 · 山", "释义累计答对 3 次，答错 1 次", "读音累计答对 4 次，答错 2 次", "部首 · #23"])}
