"""Fictional account responses for the three personal publishing readers."""
from datetime import datetime, timedelta, timezone


def cases():
    stamp = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    return {
        "devto": dict(job={}, replies=[
            ("dev.to", "GET /api/users/me", dict(id=103, username="garden")),
            ("dev.to", "GET /api/articles/me/published?", [
                dict(id=204, user=dict(username="garden"), title="A sensor for the greenhouse",
                     published_at=stamp, description="Building a moisture meter", tag_list=["iot", "python"])]),
        ], expected=["A sensor for the greenhouse", "Building a moisture meter", "#iot"]),
        "mastodon": dict(job={}, replies=[
            ("mastodon.social", "GET /api/v1/accounts/verify_credentials", dict(id="301")),
            ("mastodon.social", "GET /api/v1/accounts/301/statuses?", [
                dict(id="401", account=dict(id="301"), visibility="public", created_at=stamp, sensitive=False,
                     content="<p>First tomato harvest</p>", quote=None, reblog=None, in_reply_to_id=None,
                     in_reply_to_account_id=None)]),
        ], expected="First tomato harvest"),
        "wordpress": dict(job={}, replies=[
            ("public-api.wordpress.com", "GET /rest/v1.1/me?", dict(ID=501, token_site_id=601)),
            ("public-api.wordpress.com", "GET /rest/v1.1/me/posts?", dict(posts=[
                dict(ID=701, site_ID=601, author=dict(ID=501), type="post", status="publish",
                     has_password=False, date=stamp, title="A spring garden", excerpt="<p>Basil &amp; thyme</p>")])),
        ], expected=["A spring garden", "Basil & thyme"]),
    }
