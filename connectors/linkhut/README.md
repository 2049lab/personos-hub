# Linkhut

Up to 50 recent personal bookmarks, including private entries, tags and notes. Saved links omit query strings and fragments. Linked pages are never opened.

Use your own [access token](https://docs.linkhut.org/overview.html) with `posts:read`. Prefer scoped OAuth. Personal tokens have unrestricted access and must stay on your own Mac. Use a distinct account label for each login and keep the label when rotating tokens. The API response does not identify the account.

Open **Connectors → PersonOS Hub**, review the [worker](../../shared/personal/personal.py), install **Linkhut** and choose **Connect**. Python runs with your user permissions. The Mac saves the token in Keychain.

Every 15 minutes while running, the Mac rechecks this window using stable record IDs. Updates outside the window may be missed. Failed runs publish nothing. Reconnect if access expires. Stop in **Installed** and revoke the token with the service. Previously saved records remain, including records removed upstream.

[API reference](https://docs.linkhut.org/posts.html) · [Manifest](connector.json)

## 中文指南

读取本人最近 50 条书签，包括私密收藏、标签和备注。链接去除查询参数和片段，不打开原网页。

使用本人具有 `posts:read` 权限的[访问令牌](https://docs.linkhut.org/overview.html)，优先选择限定范围的 OAuth 令牌。个人令牌权限较广，仅限本人在自己的 Mac 使用。 每个账号使用不同代号，更新令牌时保留原代号。此接口的返回值无法识别账号。

在「连接器 → PersonOS Hub」查看[插件代码](../../shared/personal/personal.py)，安装 **Linkhut** 后点「连接」。Python 插件以当前用户权限执行，令牌保存在本机钥匙串。

Mac 运行时每 15 分钟按相同记录 ID 复查上述范围。超出范围的更新可能遗漏。采集失败时不会写入本轮数据，授权失效后可重新连接。在「已安装」中停止采集，并到服务端撤销令牌。已保存的记录会保留，包括来源已删除的记录。

[官方接口说明](https://docs.linkhut.org/posts.html) · [安装清单](connector.json)
