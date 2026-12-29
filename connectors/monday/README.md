# monday.com

Use a [personal API token](https://developer.monday.com/api-reference/docs/authentication) and one **numeric board ID** from the board URL. The token inherits your access and may permit writes. The worker sends only GraphQL read queries for [your identity](https://developer.monday.com/api-reference/reference/me), column IDs and types, and [items assigned to you](https://developer.monday.com/api-reference/reference/people).

Uses the first People column in API order and checks the first 100 matching items for your individual ID. Saves board and item IDs, name and last update time. Other People columns, team-only assignments, comments and attachments are excluded. Changing column order can change the selection.

In **Connectors → PersonOS Hub**, review the [Python worker](../../shared/workaccounts/workaccounts.py) and [manifest](connector.json), install **monday.com** and choose **Connect**. It runs as your Mac user. The Mac stores the credential in Keychain.

Every 15 minutes the worker checks one page again. Returned edits reuse record IDs. Older or removed items may fall outside the page and remain saved. A failed run publishes nothing. Reconnect after expiry or to change accounts. Stop in **Installed** and revoke the credential at the provider.

## 中文指南

在开发者中心获取[个人 API 令牌](https://developer.monday.com/api-reference/docs/authentication)，另填看板网址中的**数字看板 ID**。令牌继承本人权限，可能允许写入。插件只发 GraphQL 查询，读取[本人身份](https://developer.monday.com/api-reference/reference/me)、列 ID、列类型及[分配给本人的条目](https://developer.monday.com/api-reference/reference/people)。

使用接口返回的第一个人员列，检查首批 100 个匹配条目是否直接分配给本人。保存看板和条目 ID、名称及最后更新时间。跳过其他人员列、仅指派给团队的条目、评论和附件。调整列顺序会影响采集范围。

在「连接器 → PersonOS Hub」查看 [Python 插件代码](../../shared/workaccounts/workaccounts.py)和[安装清单](connector.json)，安装 **monday.com** 后点「连接」。插件以当前 Mac 用户权限运行，凭证保存在本机钥匙串。

每 15 分钟重新检查一页。返回的修改沿用原记录 ID，超出页面或已移除的旧记录会保留。失败时不写入。凭证失效或需要切换账号时请重新连接。在「已安装」中停止采集，并在服务端撤销凭证。
