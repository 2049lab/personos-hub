# Mastodon.social

Mastodon.social is no longer available for installation from the default PersonOS Hub. This guide documents existing installations. You can stop collection or remove the plugin in **Installed**.

Revisit the ideas you posted on **mastodon.social**. The collector verifies your account, checks up to 40 recent statuses and saves your original public text and posting time. It skips replies, boosts, quotes, non-public posts, sensitive or content-warning posts and attachments. No timeline or inbox is collected.

The [Python reader](../../shared/creation/creation.py) runs with your user permissions. It uses the token to verify your account and omits it when fetching public posts. The Mac checks every 15 minutes while running. Posts outside this window can be missed.

Stop collection in **Installed** and revoke the token on mastodon.social. Previously saved records remain even if a post is deleted or its visibility changes.

[Account API](https://docs.joinmastodon.org/methods/accounts/) · [Manifest](connector.json)

## 中文指南

Mastodon.social 已从 PersonOS 默认市场下架。以下说明仅供旧版安装参考。可在「已安装」中停止采集或卸载插件。

回顾自己在 **mastodon.social** 公开发表的想法。插件核验登录账号，每次检查最多 40 条近期状态，只保存本人公开原创帖的文字和发布时间。跳过回复、转发、引用帖、非公开帖、敏感或带内容警告的帖子及附件。不采集时间线或收件箱。

[Python 采集器](../../shared/creation/creation.py)以当前用户权限运行，仅在核验账号时发送令牌，查询公开帖子时不发送令牌。Mac 客户端运行期间每 15 分钟检查一次，超出范围的记录可能遗漏。

可在「已安装」中停止采集，并在 mastodon.social 撤销令牌。来源删除帖子或调整可见范围后，已保存的记录会保留。

[账号接口说明](https://docs.joinmastodon.org/methods/accounts/) · [安装清单](connector.json)
