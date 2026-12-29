# Slack Live

Read recent messages in **one approved workspace channel** on a schedule. For a previous export, use [Slack file import](../slack/README.md).

1. Get workspace approval for collecting and retaining messages. Use an internal [Slack app](https://docs.slack.dev/authentication/installing-with-oauth/) with `channels:read` and `channels:history` for a public channel, or `groups:read` and `groups:history` for a private channel. Invite the bot to that channel or use your own authorized user grant.
2. Review the [worker](../../shared/directmedia/directmedia.py) and [manifest](connector.json). It runs with your Mac user permissions. Install **Slack Live** in PersonOS Hub and choose **Connect**. Enter a [bot or user OAuth token](https://docs.slack.dev/authentication/tokens/) (`xoxb-` or `xoxp-`) and the channel ID (`C…` or `G…`). Use the ID from channel details, without a URL or #. The host stores the token in Keychain.
3. The worker checks [identity](https://docs.slack.dev/reference/methods/auth.test/) and [channel type](https://docs.slack.dev/reference/methods/conversations.info/) before requesting the latest 15 [history entries](https://docs.slack.dev/reference/methods/conversations.history/). It saves channel name, author ID, message text and time for visible human messages. DMs, group DMs, bots, files and separate thread histories are excluded.

Retries use the workspace, authorized identity, channel ID and original message timestamp. Edits in the window reuse that ID. Busy channels can have gaps. A failed request or rate limit saves no batch. Reconnect if the token expires or you change accounts. Stop in **Installed** and revoke access in Slack. Earlier records remain until separately deleted. Follow the [Slack API terms](https://slack.com/terms-of-service/api) and your workspace retention rules. Do not use this connector for bulk export or model training.

## 中文指南

定时读取一个获准的工作区频道。已有导出文件仍可走 [Slack 文件导入](../slack/README.md)。

1. 先取得工作区对消息采集和保存的授权。为内部 [Slack 应用](https://docs.slack.dev/authentication/installing-with-oauth/)配置最小权限。公开频道用 `channels:read` 和 `channels:history`，私有频道用 `groups:read` 和 `groups:history`。将机器人邀请进该频道，或使用自己授权的用户令牌。
2. 在 PersonOS Hub 检查[代码](../../shared/directmedia/directmedia.py)和[清单](connector.json)。插件以当前 Mac 用户权限运行。安装 **Slack Live**，点「连接」，填写[机器人或用户 OAuth 令牌](https://docs.slack.dev/authentication/tokens/)（`xoxb-` 或 `xoxp-`），以及频道详情里的 ID（以 C 或 G 开头，不填网址或 # 名称）。令牌由宿主存入钥匙串。
3. 每轮检查账号和频道，再读取[最近 15 条消息](https://docs.slack.dev/reference/methods/conversations.history/)，仅保存可见的真人消息正文、作者 ID、频道名及时间。排除私信、群私信和机器人，不下载文件，也不展开讨论串。

同一账号和频道内按原始消息时间去重，窗口内的编辑沿用原 ID。繁忙时可能漏掉较早的消息。限流或授权失败时不写入，令牌失效或切换账号时重新连接。在「已安装」停用并在 Slack 撤销授权，已保存的记录需单独删除。遵守[平台条款](https://slack.com/terms-of-service/api)和工作区保留规则，禁止批量导出或用于模型训练。
