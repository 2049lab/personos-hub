"""Only fictional notification headers and members. Payloads are never published."""
from __future__ import annotations

OWNER = 571
MEMBER = dict(success=True, result=dict(id=OWNER, username="hidden-reader"))
ORIGIN = "www.v2ex.com"


def notification(key, action="里回复了你", title="阳台上如何种薄荷", target="/t/133#reply3", **fields):
    text = (f'<a href="/member/hidden-sender"><strong>hidden-sender</strong></a> 在 '
            f'<a href="{target}" class="topic-link">{title}</a> {action}')
    return dict(id=key, member_id=645, for_member_id=OWNER, text=text, created=1767225600 + key,
                payload="hidden original body", payload_rendered="<p>hidden HTML body</p>",
                member=dict(username="hidden-sender")) | fields


def cases():
    return {"v2ex": dict(job={}, replies=[
        (ORIGIN, "GET /api/v2/member", MEMBER),
        (ORIGIN, "GET /api/v2/notifications", dict(success=True, result=[
            notification(7), notification(8, "中提到了你", "Water &amp; light", "/t/135#r_900"),
            notification(9, "感谢了你", "hidden unrelated title"),
        ])),
    ], expected=["回复", "阳台上如何种薄荷", "提及", "Water & light", "https://www.v2ex.com/t/135"])}
