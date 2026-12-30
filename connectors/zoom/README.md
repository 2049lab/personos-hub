# Zoom

Create a user-managed [Zoom OAuth app](https://developers.zoom.us/docs/integrations/oauth/) with `user:read:user` and `meeting:read:list_meetings`. Complete the authorization code flow in your trusted client. Enter Client ID, Client Secret and the latest refresh token. The Mac renews access each run. Keep this grant exclusive to this connection.

Reads [your profile](https://developers.zoom.us/docs/api/users/) and the first 100 [previous scheduled meetings](https://developers.zoom.us/docs/api/meetings/). It keeps meetings that list you as host, have a scheduled start within the past seven days and have passed their scheduled end. It saves the instance UUID, topic, scheduled start and planned duration. The schedule cannot confirm that the meeting took place or that you attended. The plugin skips instant meetings, meetings without a fixed time, join URLs, agendas and invitees.

In **Connectors → PersonOS Hub**, review the [Python worker](../../shared/morework/morework.py) and [manifest](connector.json), install **Zoom** and choose **Connect**. It runs as your Mac user. The Mac stores the credential in Keychain.

Every 15 minutes the worker checks one page again. Returned edits reuse record IDs. Older or removed items may fall outside the page and remain saved. A failed run publishes nothing. Reconnect after expiry or to change accounts. Stop in **Installed** and revoke the credential at the provider.

## 中文指南

创建用户级 [Zoom OAuth 应用](https://developers.zoom.us/docs/integrations/oauth/)，只选 `user:read:user`、`meeting:read:list_meetings`。在可信客户端完成授权码流程，输入 Client ID、Client Secret 和最新的刷新令牌。Mac 每轮自动续期，请将这份授权仅用于此连接。

读取[本人资料](https://developers.zoom.us/docs/api/users/)和首批 100 条[过往会议日程](https://developers.zoom.us/docs/api/meetings/)。仅保留我被列为主持人、计划开始时间在近七天内且计划结束时间已过的日程。保存实例 UUID、主题、计划开始时间和预定时长。日程无法证实会议是否召开或我是否出席。跳过即时会议、无固定时间的会议、入会链接、议程和受邀人。

在「连接器 → PersonOS Hub」查看 [Python 插件代码](../../shared/morework/morework.py)和[安装清单](connector.json)，安装 **Zoom** 后点「连接」。插件以当前 Mac 用户权限运行，凭证保存在本机钥匙串。

每 15 分钟重新检查一页。返回的修改沿用原记录 ID，超出页面或已移除的旧记录会保留。失败时不写入。凭证失效或需要切换账号时请重新连接。在「已安装」中停止采集，并在服务端撤销凭证。
