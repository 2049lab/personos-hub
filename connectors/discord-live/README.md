# Discord Live

Sync visible text from **one authorized server text or announcement channel** through a bot. Existing exports still work with [Discord file import](../discord/README.md).

1. Obtain server approval and notify participants before saving messages. Use a dedicated, consenting channel. In the [Developer Portal](https://discord.com/developers/applications), create your bot and enable [Message Content Intent](https://docs.discord.com/developers/events/gateway#message-content-intent) with approval where required. Grant only **View Channel** and **Read Message History** for that channel. No administrator permission is needed.
2. Review the [worker](../../shared/directmedia/directmedia.py) and [manifest](connector.json). It runs with your Mac user permissions. Install **Discord Live** in PersonOS Hub and choose **Connect**. Enter the raw [bot token](https://docs.discord.com/developers/reference#authentication) without a prefix and the numeric channel ID from Developer Mode. Never use a user token. The host stores the bot token in Keychain.
3. The worker verifies the bot and [channel type](https://docs.discord.com/developers/resources/channel#channel-object-channel-types), then checks at most [100 recent messages](https://docs.discord.com/developers/resources/message#get-channel-messages). It saves channel name, username, text and time for nonempty human posts and replies. No DMs, other channels, threads, attachments or embedded messages are fetched. Missing permissions can produce an empty result.

A retry or edit uses the same bot, server, channel and message IDs. More than 100 intervening posts can leave gaps. A failed request saves no batch. Reconnect for a different bot or channel. Stop in **Installed** and remove the bot or revoke its token. Delete previously saved records separately. Follow the [Developer Policy](https://support-dev.discord.com/hc/en-us/articles/8563934450327-Discord-Developer-Policy). No scraping, profiling or model training.

## 中文指南

仅通过机器人定时读取一个已授权服务器的文字或公告频道。已有导出文件仍可走 [Discord 文件导入](../discord/README.md)。

1. 先取得服务器管理方授权并告知频道成员。建议使用成员明确同意的专用频道。在[开发者后台](https://discord.com/developers/applications)创建机器人，按要求启用或申请 [Message Content Intent](https://docs.discord.com/developers/events/gateway#message-content-intent)。仅授予该频道的「查看频道」「读取消息历史」权限，无需管理员权限。
2. 检查[代码](../../shared/directmedia/directmedia.py)和[清单](connector.json)。插件以当前 Mac 用户权限运行。在 PersonOS Hub 安装 **Discord Live**，点「连接」，填写不带前缀的[机器人令牌](https://docs.discord.com/developers/reference#authentication)和开发者模式中复制的数字频道 ID。禁止使用个人账号令牌。机器人令牌由宿主存入钥匙串。
3. 插件先核实机器人身份与频道类型，再检查[最近 100 条消息](https://docs.discord.com/developers/resources/message#get-channel-messages)。仅保存有正文的真人消息与回复，包含频道名、用户名、正文和时间。不会读取私信、其他频道或讨论串，不下载附件或嵌入消息。缺少权限时结果可能为空。

同一机器人和服务器按频道、消息 ID 去重，编辑沿用原 ID。两轮之间超过 100 条时可能漏采。请求失败不写入。更换机器人或频道时重新连接。在「已安装」停用并移除机器人或撤销令牌，已保存的记录需单独删除。遵守[开发者政策](https://support-dev.discord.com/hc/en-us/articles/8563934450327-Discord-Developer-Policy)，禁止爬取、画像或模型训练。
