# PagerDuty

Use a [personal REST API key](https://support.pagerduty.com/docs/using-the-api) for the US service. Account-wide keys cannot identify you. A personal key inherits your permissions. Only reads of `/users/me` and `/incidents` are made under the [official API schema](https://github.com/PagerDuty/api-schema/blob/main/reference/REST/openapiv3.json).

Checks up to 100 incidents created in the past 30 days and still assigned directly to you, newest first. Saves ID, title, service name, creation time, status and urgency. Triggered and acknowledged incidents qualify. Resolved or reassigned incidents leave the selection. Alert bodies and notes are excluded.

In **Connectors → PersonOS Hub**, review the [Python worker](../../shared/workaccounts/workaccounts.py) and [manifest](connector.json), install **PagerDuty** and choose **Connect**. It runs as your Mac user. The Mac stores the credential in Keychain.

Every 15 minutes the worker checks one page again. Returned edits reuse record IDs. Older or removed items may fall outside the page and remain saved. A failed run publishes nothing. Reconnect after expiry or to change accounts. Stop in **Installed** and revoke the credential at the provider.

## 中文指南

在美国区使用[个人 REST API 密钥](https://support.pagerduty.com/docs/using-the-api)。账号级密钥无法识别本人。个人密钥继承你的权限，插件按照[官方接口定义](https://github.com/PagerDuty/api-schema/blob/main/reference/REST/openapiv3.json)只读 `/users/me` 和 `/incidents`。

按创建时间倒序检查最近 30 天内创建、当前直接指派给本人的最多 100 条事件。保存 ID、标题、服务名、创建时间、状态和紧急程度。只收录已触发或已确认的事件，解决或转派后移出采集范围。跳过告警正文和备注。

在「连接器 → PersonOS Hub」查看 [Python 插件代码](../../shared/workaccounts/workaccounts.py)和[安装清单](connector.json)，安装 **PagerDuty** 后点「连接」。插件以当前 Mac 用户权限运行，凭证保存在本机钥匙串。

每 15 分钟重新检查一页。返回的修改沿用原记录 ID，超出页面或已移除的旧记录会保留。失败时不写入。凭证失效或需要切换账号时请重新连接。在「已安装」中停止采集，并在服务端撤销凭证。
