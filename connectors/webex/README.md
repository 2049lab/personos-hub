# Webex

Register a personal [Webex OAuth integration](https://developer.webex.com/create/docs/authentication) with `spark:people_read` and `meeting:schedules_read`. Complete the authorization code flow in a trusted client. Enter Client ID, Client Secret and refresh token. The Mac renews access each run. Use a separate grant for this connection.

Checks [your identity](https://developer.webex.com/meeting/docs/api/guides/troubleshooting) and the first 100 [meeting instances](https://developer.webex.com/meeting/docs/meetings) in the past seven days. Only ended meetings whose host email matches your profile qualify. Saves instance ID, title and start and end times. Excludes email fields, host keys, links, attendees, recordings and transcripts.

In **Connectors → PersonOS Hub**, review the [Python worker](../../shared/morework/morework.py) and [manifest](connector.json), install **Webex** and choose **Connect**. It runs as your Mac user. The Mac stores the credential in Keychain.

Every 15 minutes the worker checks one page again. Returned edits reuse record IDs. Older or removed items may fall outside the page and remain saved. A failed run publishes nothing. Reconnect after expiry or to change accounts. Stop in **Installed** and revoke the credential at the provider.

## 中文指南

创建个人 [Webex OAuth 集成](https://developer.webex.com/create/docs/authentication)，只选 `spark:people_read`、`meeting:schedules_read`。在可信客户端完成授权码流程，输入 Client ID、Client Secret 和刷新令牌。Mac 每轮自动续期，请为此连接单独授权。

读取[本人资料](https://developer.webex.com/meeting/docs/api/guides/troubleshooting)及最近七天的首批 100 条[会议实例](https://developer.webex.com/meeting/docs/meetings)。只保存已结束且主持人邮箱与本人资料匹配的会议 ID、标题和起止时间。跳过邮箱字段、主持人密钥、链接、参会人、录制文件和转写。

在「连接器 → PersonOS Hub」查看 [Python 插件代码](../../shared/morework/morework.py)和[安装清单](connector.json)，安装 **Webex** 后点「连接」。插件以当前 Mac 用户权限运行，凭证保存在本机钥匙串。

每 15 分钟重新检查一页。返回的修改沿用原记录 ID，超出页面或已移除的旧记录会保留。失败时不写入。凭证失效或需要切换账号时请重新连接。在「已安装」中停止采集，并在服务端撤销凭证。
