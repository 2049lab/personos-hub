# Calendly

Create a [personal access token](https://developer.calendly.com/docs/authentication/scopes) with `users:read` and `scheduled_events:read`. The worker uses [your own URI](https://developer.calendly.com/api-docs/calendly-api/users/get-current-user) to request [your events](https://developer.calendly.com/api-docs/calendly-api/scheduled-events/list-scheduled-events).

Checks up to 100 events starting in the past or next seven days, latest start first. Only your memberships qualify. Saves the event ID, name, status (including returned cancellations), start and end. Skips guest fields, locations and meeting links.

In **Connectors → PersonOS Hub**, review the [Python worker](../../shared/workaccounts/workaccounts.py) and [manifest](connector.json), install **Calendly** and choose **Connect**. It runs as your Mac user. The Mac stores the credential in Keychain.

Every 15 minutes the worker checks one page again. Returned edits reuse record IDs. Older or removed items may fall outside the page and remain saved. A failed run publishes nothing. Reconnect after expiry or to change accounts. Stop in **Installed** and revoke the credential at the provider.

## 中文指南

创建[个人访问令牌](https://developer.calendly.com/docs/authentication/scopes)，只选 `users:read` 和 `scheduled_events:read`。插件使用[本人 URI](https://developer.calendly.com/api-docs/calendly-api/users/get-current-user)查询[个人日程](https://developer.calendly.com/api-docs/calendly-api/scheduled-events/list-scheduled-events)。

按开始时间倒序检查前后各七天内开始的最多 100 条日程，再核对本人是否在主持人列表中。保存日程 ID、名称、状态、开始和结束时间，包含接口返回的取消状态。跳过访客字段、地点和会议链接。

在「连接器 → PersonOS Hub」查看 [Python 插件代码](../../shared/workaccounts/workaccounts.py)和[安装清单](connector.json)，安装 **Calendly** 后点「连接」。插件以当前 Mac 用户权限运行，凭证保存在本机钥匙串。

每 15 分钟重新检查一页。返回的修改沿用原记录 ID，超出页面或已移除的旧记录会保留。失败时不写入。凭证失效或需要切换账号时请重新连接。在「已安装」中停止采集，并在服务端撤销凭证。
