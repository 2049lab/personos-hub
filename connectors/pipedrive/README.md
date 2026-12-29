# Pipedrive

Use your [personal API token](https://pipedrive.readme.io/docs/core-api-concepts-authentication). It can access all your data in the company. The worker only reads [your identity and company domain](https://pipedrive.readme.io/docs/how-to-get-the-company-domain), then [activities](https://developers.pipedrive.com/docs/api/v1/Activities) from that company’s `*.pipedrive.com` API.

Checks the 100 most recently updated activities you own. Saves ID, subject, type, completion status, due date when present and update time. Subjects may contain client details. Notes, attendee fields, deals and contact records are excluded. Rotating a token also affects other integrations using it.

In **Connectors → PersonOS Hub**, review the [Python worker](../../shared/workaccounts/workaccounts.py) and [manifest](connector.json), install **Pipedrive** and choose **Connect**. It runs as your Mac user. The Mac stores the credential in Keychain.

Every 15 minutes the worker checks one page again. Returned edits reuse record IDs. Older or removed items may fall outside the page and remain saved. A failed run publishes nothing. Reconnect after expiry or to change accounts. Stop in **Installed** and revoke the credential at the provider.

## 中文指南

使用[个人 API 令牌](https://pipedrive.readme.io/docs/core-api-concepts-authentication)。它能访问本人在该公司的全部数据。插件只读[本人资料及公司域名](https://pipedrive.readme.io/docs/how-to-get-the-company-domain)，再从该公司的 `*.pipedrive.com` 接口读取[活动](https://developers.pipedrive.com/docs/api/v1/Activities)。

检查本人负责的最近更新的 100 条活动，保存 ID、主题、类型、完成状态、可用的到期日及更新时间。主题可能含客户信息，跳过备注、参会人字段、交易和联系人记录。更换令牌也会影响其他使用同一令牌的集成。

在「连接器 → PersonOS Hub」查看 [Python 插件代码](../../shared/workaccounts/workaccounts.py)和[安装清单](connector.json)，安装 **Pipedrive** 后点「连接」。插件以当前 Mac 用户权限运行，凭证保存在本机钥匙串。

每 15 分钟重新检查一页。返回的修改沿用原记录 ID，超出页面或已移除的旧记录会保留。失败时不写入。凭证失效或需要切换账号时请重新连接。在「已安装」中停止采集，并在服务端撤销凭证。
