# Pushbullet

From the latest 50 active pushes, saves notes and links you sent to yourself. Skips encrypted pushes, other people, files and mirrored notifications. Link queries and fragments are omitted.

Use your own access token from [Account Settings](https://www.pushbullet.com/#settings/account) or personal OAuth. This token can control the account even though the worker only reads it.

Open **Connectors → PersonOS Hub**, review the [worker](../../shared/personal/personal.py), install **Pushbullet** and choose **Connect**. Python runs with your user permissions. The Mac saves the token in Keychain.

Every 15 minutes while running, the Mac rechecks this window using stable record IDs. Updates outside the window may be missed. Failed runs publish nothing. Reconnect if access expires. Stop in **Installed** and revoke the token with the service. Previously saved records remain, including records removed upstream.

[API reference](https://docs.pushbullet.com/) · [Manifest](connector.json)

## 中文指南

从最近 50 条有效推送中保存本人发给自己的文字和链接，跳过加密推送、其他人的消息、文件和镜像通知。链接去除查询参数和片段。

从[账号设置](https://www.pushbullet.com/#settings/account)获取本人的访问令牌，或使用本人的 OAuth 令牌。插件只读，但令牌本身具有完整账号权限。

在「连接器 → PersonOS Hub」查看[插件代码](../../shared/personal/personal.py)，安装 **Pushbullet** 后点「连接」。Python 插件以当前用户权限执行，令牌保存在本机钥匙串。

Mac 运行时每 15 分钟按相同记录 ID 复查上述范围。超出范围的更新可能遗漏。采集失败时不会写入本轮数据，授权失效后可重新连接。在「已安装」中停止采集，并到服务端撤销令牌。已保存的记录会保留，包括来源已删除的记录。

[官方接口说明](https://docs.pushbullet.com/) · [安装清单](connector.json)
