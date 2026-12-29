# Mastodon.social

Revisit the ideas you posted on **mastodon.social**. The collector verifies your account, checks up to 40 recent statuses and saves your original public text and posting time. It skips replies, boosts, quotes, non-public posts, sensitive or content-warning posts and attachments. No timeline or inbox is collected.

1. Obtain a [user access token](https://docs.joinmastodon.org/client/authorized/) on **mastodon.social** with only `profile` or `read:accounts`. The token verifies your account. The request for public statuses omits the token. You can create an app in [Development](https://mastodon.social/settings/applications) and use its personal access token. Use this connector only with a token from this instance.
2. In **Connectors → PersonOS Hub**, review [the reader](../../shared/creation/creation.py), install **Mastodon.social**, choose **Connect** and paste the user token. The Mac stores it in Keychain. Python runs with your user permissions.
3. The Mac checks every 15 minutes while running. Status IDs stay stable on replay. Posts outside this window can be missed. Failed reads publish nothing. Reconnect if access expires.

Stop collection in **Installed** and revoke the token on mastodon.social. Previously saved records remain even if a post is deleted or its visibility changes.

[Account API](https://docs.joinmastodon.org/methods/accounts/) · [Manifest](connector.json)

## 中文指南

回顾自己在 **mastodon.social** 公开发表的想法。插件核验登录账号，每次检查最多 40 条近期状态，只保存本人公开原创帖的文字和发布时间。跳过回复、转发、引用帖、非公开帖、敏感或带内容警告的帖子及附件。不采集时间线或收件箱。

1. 在 **mastodon.social** 获取仅启用 `profile` 或 `read:accounts` 权限的[用户访问令牌](https://docs.joinmastodon.org/client/authorized/)。令牌仅用于核验账号，查询公开帖子时不发送令牌。可在[开发设置](https://mastodon.social/settings/applications)中新建应用，使用其个人访问令牌。此插件只适用于该站点，请勿填入其他实例的令牌。
2. 在「连接器 → PersonOS Hub」检查[采集代码](../../shared/creation/creation.py)，安装 **Mastodon.social**，点击「连接」并粘贴用户令牌。Mac 将令牌存入钥匙串。Python 插件以当前用户权限运行。
3. Mac 运行时每 15 分钟复查一次，同一帖子沿用原记录 ID。超出范围的记录可能遗漏。读取失败时不写入，令牌过期后请重新连接。

可在「已安装」中停止采集，并在 mastodon.social 撤销令牌。来源删除帖子或调整可见范围后，已保存的记录会保留。

[账号接口说明](https://docs.joinmastodon.org/methods/accounts/) · [安装清单](connector.json)
