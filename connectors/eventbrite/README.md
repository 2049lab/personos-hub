# Eventbrite

The first page of your own ticket orders, with order date, status, event name and start time when available. Payment details, tickets and attendee profiles are excluded.

Use the private token for your own account from [API Keys](https://www.eventbrite.com/account-settings/apps), or a personal OAuth access token. Never enter a client secret.

Open **Connectors → PersonOS Hub**, review the [worker](../../shared/personal/personal.py), install **Eventbrite** and choose **Connect**. Python runs with your user permissions. The Mac saves the token in Keychain.

Every 15 minutes while running, the Mac rechecks this window using stable record IDs. Updates outside the window may be missed. Failed runs publish nothing. Reconnect if access expires. Stop in **Installed** and revoke the token with the service. Previously saved records remain, including records removed upstream.

[API reference](https://www.eventbrite.com/platform/new/api/) · [Manifest](connector.json)

## 中文指南

读取本人活动订单首页，保存下单时间、状态以及接口提供的活动名称和开始时间。跳过支付详情、票券和参加者资料。

使用 [API Keys](https://www.eventbrite.com/account-settings/apps) 中本人账号的 Private Token 或个人 OAuth 访问令牌。不要填写应用密钥。

在「连接器 → PersonOS Hub」查看[插件代码](../../shared/personal/personal.py)，安装 **Eventbrite** 后点「连接」。Python 插件以当前用户权限执行，令牌保存在本机钥匙串。

Mac 运行时每 15 分钟按相同记录 ID 复查上述范围。超出范围的更新可能遗漏。采集失败时不会写入本轮数据，授权失效后可重新连接。在「已安装」中停止采集，并到服务端撤销令牌。已保存的记录会保留，包括来源已删除的记录。

[官方接口说明](https://www.eventbrite.com/platform/new/api/) · [安装清单](connector.json)
