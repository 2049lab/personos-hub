# Cal.com

Create a personal [API key](https://cal.com/blog/where-is-my-api-key-and-what-can-it-do) beginning with `cal_`. The key can permit changes. The worker only reads [your profile](https://cal.com/docs/api-reference/v2/me/get-my-profile) and [bookings](https://cal.com/docs/api-reference/v2/bookings/get-all-bookings) on hosted Cal.com.

The first 100 bookings within the past and next seven days are checked against your host ID. Each match saves its UID, title, status, start and end, including cancellations returned by the API. Attendee fields, locations, descriptions and meeting URLs are excluded. Titles may contain names.

In **Connectors → PersonOS Hub**, review the [Python worker](../../shared/workaccounts/workaccounts.py) and [manifest](connector.json), install **Cal.com** and choose **Connect**. It runs as your Mac user. The Mac stores the credential in Keychain.

Every 15 minutes the worker checks one page again. Returned edits reuse record IDs. Older or removed items may fall outside the page and remain saved. A failed run publishes nothing. Reconnect after expiry or to change accounts. Stop in **Installed** and revoke the credential at the provider.

## 中文指南

创建以 `cal_` 开头的[个人 API 密钥](https://cal.com/blog/where-is-my-api-key-and-what-can-it-do)。密钥可能允许写入，插件只读取 Cal.com 云服务上的[本人资料](https://cal.com/docs/api-reference/v2/me/get-my-profile)和[预约](https://cal.com/docs/api-reference/v2/bookings/get-all-bookings)。

检查起止时间都在前后各七天内的首批 100 条预约，只保存主持人包含本人的记录。保存预约 UID、标题、状态、开始和结束时间，包含接口返回的取消状态。跳过参会人字段、地点、描述和会议链接，标题可能包含姓名。

在「连接器 → PersonOS Hub」查看 [Python 插件代码](../../shared/workaccounts/workaccounts.py)和[安装清单](connector.json)，安装 **Cal.com** 后点「连接」。插件以当前 Mac 用户权限运行，凭证保存在本机钥匙串。

每 15 分钟重新检查一页。返回的修改沿用原记录 ID，超出页面或已移除的旧记录会保留。失败时不写入。凭证失效或需要切换账号时请重新连接。在「已安装」中停止采集，并在服务端撤销凭证。
