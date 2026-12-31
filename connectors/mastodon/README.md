# Mastodon.social

Revisit the ideas you posted on **mastodon.social**. The collector verifies your account, checks up to 40 recent statuses and saves your original public text and posting time. It skips replies, boosts, quotes, non-public posts, sensitive or content-warning posts and attachments. No timeline or inbox is collected.

1. Install **Mastodon.social** from the default PersonOS Hub on a Mac with browser sign-in. Choose **Connect**, sign in on mastodon.social and approve profile access. This collector supports only that instance.
2. Return to PersonOS, review the preview and allow collection. The Mac stores the grant in Keychain. The [Python reader](../../shared/creation/creation.py) runs with your user permissions. It uses the token to verify your account and omits it when fetching public posts.
3. The Mac checks every 15 minutes while running. Status IDs stay stable on replay. Posts outside this window can be missed. Failed reads publish nothing. Reconnect if access expires.

Stop collection in **Installed** and revoke the token on mastodon.social. Previously saved records remain even if a post is deleted or its visibility changes.

[Account API](https://docs.joinmastodon.org/methods/accounts/) · [Manifest](connector.json)

## 中文指南

回顾自己在 **mastodon.social** 公开发表的想法。插件核验登录账号，每次检查最多 40 条近期状态，只保存本人公开原创帖的文字和发布时间。跳过回复、转发、引用帖、非公开帖、敏感或带内容警告的帖子及附件。不采集时间线或收件箱。

1. 在支持浏览器授权的 Mac 客户端上，从默认市场安装 **Mastodon.social**。点「连接」，在 mastodon.social 登录并允许读取个人资料。仅支持该站点。
2. 回到 PersonOS 查看采集范围，点「允许采集」。Mac 将凭据保存在本机钥匙串。[Python 采集器](../../shared/creation/creation.py)以当前用户权限运行，仅在核验账号时发送令牌，查询公开帖子时不发送令牌。
3. Mac 运行时每 15 分钟复查一次，同一帖子沿用原记录 ID。超出范围的记录可能遗漏。读取失败时不写入，令牌过期后请重新连接。

可在「已安装」中停止采集，并在 mastodon.social 撤销令牌。来源删除帖子或调整可见范围后，已保存的记录会保留。

[账号接口说明](https://docs.joinmastodon.org/methods/accounts/) · [安装清单](connector.json)
