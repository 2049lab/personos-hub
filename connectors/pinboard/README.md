# Pinboard

Up to 50 recent personal bookmarks including private entries, tags and notes. Saved links omit query strings and fragments. Linked pages are never opened.

Enter the complete `username:TOKEN` from [Settings](https://pinboard.in/settings/password). The v1 API requires the token in the HTTPS query sent directly to api.pinboard.in. The worker never logs it or follows redirects. Rotate the token in Settings to revoke it.

Open **Connectors → PersonOS Hub**, review the [worker](../../shared/personal/personal.py), install **Pinboard** and choose **Connect**. Python runs with your user permissions. The Mac saves the token in Keychain.

Every 15 minutes while running, the Mac rechecks this window using stable record IDs. Updates outside the window may be missed. Failed runs publish nothing. Reconnect if access expires. Stop in **Installed** and revoke the token with the service. Previously saved records remain, including records removed upstream.

[API reference](https://pinboard.in/api/) · [Manifest](connector.json)

## 中文指南

读取本人最近 50 条书签，包括私密收藏、标签和备注。链接去除查询参数和片段，不打开原网页。

填写[设置页](https://pinboard.in/settings/password)完整的 `username:TOKEN`。按 v1 接口要求，令牌作为 HTTPS 查询参数直接发给 api.pinboard.in。插件不记录请求网址，也不跟随重定向。在设置页重置令牌即可撤销。

在「连接器 → PersonOS Hub」查看[插件代码](../../shared/personal/personal.py)，安装 **Pinboard** 后点「连接」。Python 插件以当前用户权限执行，令牌保存在本机钥匙串。

Mac 运行时每 15 分钟按相同记录 ID 复查上述范围。超出范围的更新可能遗漏。采集失败时不会写入本轮数据，授权失效后可重新连接。在「已安装」中停止采集，并到服务端撤销令牌。已保存的记录会保留，包括来源已删除的记录。

[官方接口说明](https://pinboard.in/api/) · [安装清单](connector.json)
