# Sentry

In Sentry SaaS, create a [personal token](https://docs.sentry.io/api/auth/) with `event:read`. Enter one **organization slug**, such as `example-team`. The worker reads the [authenticated user ID](https://docs.sentry.io/api/users/retrieve-the-current-credentials/) and [issues in this organization](https://docs.sentry.io/api/events/list-an-organizations-issues/).

Reads up to 100 unresolved issues seen in the past 14 days, most recently seen first, using `assigned:me`. Team assignments are excluded. Saves ID, short ID, title, status, level and last seen time. Titles may include exception text. Event details and stack traces are excluded.

In **Connectors → PersonOS Hub**, review the [Python worker](../../shared/workaccounts/workaccounts.py) and [manifest](connector.json), install **Sentry** and choose **Connect**. It runs as your Mac user. The Mac stores the credential in Keychain.

Every 15 minutes the worker checks one page again. Returned edits reuse record IDs. Older or removed items may fall outside the page and remain saved. A failed run publishes nothing. Reconnect after expiry or to change accounts. Stop in **Installed** and revoke the credential at the provider.

## 中文指南

在 Sentry 云服务创建只含 `event:read` 的[个人令牌](https://docs.sentry.io/api/auth/)，另填一个**组织短名**，例如 `example-team`。插件只读[当前用户 ID](https://docs.sentry.io/api/users/retrieve-the-current-credentials/)和[指定组织的问题](https://docs.sentry.io/api/events/list-an-organizations-issues/)。

用 `assigned:me` 查询近 14 天内出现、直接分配给本人的未解决问题，按最后出现时间倒序最多 100 条。排除团队指派，保存 ID、短编号、标题、状态、级别和最后出现时间。标题可能包含异常文本，跳过事件详情和调用栈。

在「连接器 → PersonOS Hub」查看 [Python 插件代码](../../shared/workaccounts/workaccounts.py)和[安装清单](connector.json)，安装 **Sentry** 后点「连接」。插件以当前 Mac 用户权限运行，凭证保存在本机钥匙串。

每 15 分钟重新检查一页。返回的修改沿用原记录 ID，超出页面或已移除的旧记录会保留。失败时不写入。凭证失效或需要切换账号时请重新连接。在「已安装」中停止采集，并在服务端撤销凭证。
