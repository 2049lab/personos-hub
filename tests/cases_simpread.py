"""A synthetic response from SimpRead Sync Assistant 1.5.4."""
from datetime import datetime


def cases():
    item = dict(idx=12, title="Migratory birds", url="https://example.org/articles/migration?session=secret#private",
                tags=["Biology/Birds", "读书"], create=datetime.now().strftime("%Y年%m月%d日 %H:%M:%S"))
    response = dict(total=1, query=dict(date="last7", token="pos-test-token-928531"), data=[item])
    route = "GET /api/unrdist?date=last7&fields=idx,title,url,create,tags&token="
    return {"simpread": dict(job=dict(account="reading-fixture"), replies=[("127.0.0.1:7026", route, response)],
                             expected=["Migratory birds", "https://example.org/articles/migration", "#Biology/Birds"])}
