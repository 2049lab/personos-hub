# Bangumi

Keep track of what you are watching, reading or playing. Checks the first 50 items in your collection and skips private entries and unavailable titles. Stores the title, medium, collection status, your rating and progress when present, a subject link and the collection update time. [Bangumi warns](https://github.com/bangumi/server/blob/master/openapi/components/user_subject_collection.yaml) that this timestamp may stay unchanged after edits to ratings and progress. The collector rechecks the first page, so changes to older entries may be missed. Excludes comments and tags.

Generate a [Bangumi personal access token](https://next.bgm.tv/demo/access-token). It may allow writes. The worker only sends GET requests to api.bgm.tv, starting with `/v0/me` to identify your collection.

Open **Connectors → PersonOS Hub** and review the [worker](../../shared/leisure/leisure.py). Install **Bangumi**, choose **Connect** and paste the token. Python runs with your user permissions. The Mac keeps the token in Keychain.

Every 15 minutes while running, PersonOS checks this window using stable record IDs. It may miss changes outside the window. Failed checks publish nothing. Reconnect when the token expires. Stop in **Installed** and revoke access at the service. Existing records remain even if you delete them upstream.

[API reference](https://bangumi.github.io/api/) · [Manifest](connector.json)

## 中文指南

回看自己在追什么、读到哪一卷、玩过哪些游戏。检查本人收藏的前 50 项，跳过私密收藏和无法获取的条目。保存标题、类别、收藏状态、已有的个人评分和进度、条目链接及收藏更新时间。[官方说明](https://github.com/bangumi/server/blob/master/openapi/components/user_subject_collection.yaml)指出，评分或进度变更有时不会更新这个时间。插件每轮重新检查首页，较早条目的变化可能遗漏。跳过评论和标签。

生成 [Bangumi 个人访问令牌](https://next.bgm.tv/demo/access-token)。令牌可能允许写入。插件只向 api.bgm.tv 发送 GET 请求，每次先通过 `/v0/me` 确认账号。

在「连接器 → PersonOS Hub」查看[插件代码](../../shared/leisure/leisure.py)，安装 **Bangumi**，点「连接」并粘贴令牌。Python 插件以当前用户权限运行，令牌保存在本机钥匙串。

PersonOS 在 Mac 上运行时每 15 分钟复查上述范围，重复记录沿用相同 ID。超出范围的变化可能遗漏，失败时整批不写入。令牌过期后请重新连接。在「已安装」中停止采集，并到服务端撤销令牌。已保存的记录会保留，包括你在来源中删除的记录。

[官方接口说明](https://bangumi.github.io/api/) · [安装清单](connector.json)
