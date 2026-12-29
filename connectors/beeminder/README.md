# Beeminder

For each personal goal updated in the last seven days, save the single latest datapoint returned by the [Beeminder API](https://api.beeminder.com/). This is a snapshot. A backdated entry keeps its original measurement time. The worker saves goal and point IDs, the goal title or slug, the value and available units. It hashes the returned username to separate accounts and omits descriptions, comments and pledge details.

1. Copy your personal **Auth Token** from [Account Settings → Apps & API](https://help.beeminder.com/article/110-apps-and-api). The token can also authorize writes. This worker sends one GET to `www.beeminder.com/api/v1/users/me.json` with `diff_since` and `skinny=true`. Beeminder requires the personal token in the HTTPS query string. The service may log the URL. The worker never logs the URL or follows redirects.
2. In **Connectors → PersonOS Hub**, review the [worker](../../shared/planning/planning.py) and [manifest](connector.json). Install **Beeminder**, choose **Connect** and enter the token. Python runs with your Mac user permissions. The Mac stores the token in Keychain.

The Mac rechecks every 15 minutes while running. Returned edits reuse goal and point IDs. Earlier points, updates outside the window and deletions may be missed. An error publishes nothing. Reconnect after switching accounts or replacing a token. A username change starts a new account scope. Stop in **Installed** and regenerate the token in Beeminder. Saved records remain.

## 中文指南

从 [Beeminder 官方接口](https://api.beeminder.com/)读取近七天有更新的个人目标，每个目标只取返回的最新一个数据点。补录时保留原测量时间。保存目标和数据点 ID、目标标题或短名、数值和可用单位。用用户名的哈希区分账号，跳过描述、评论和承诺金额。

1. 在[账号设置 → Apps & API](https://help.beeminder.com/article/110-apps-and-api)复制个人 **Auth Token**。此令牌也能授权写入。插件只向 `www.beeminder.com/api/v1/users/me.json` 发起一次 GET，使用 `diff_since` 和 `skinny=true` 限制范围。按官方要求，个人令牌放在 HTTPS 查询参数中，服务端可能记录网址。插件不记录网址，也不会跟随重定向。
2. 在「连接器 → PersonOS Hub」检查[插件代码](../../shared/planning/planning.py)和[安装清单](connector.json)，安装 **Beeminder** 后点「连接」并填写令牌。Python 插件以当前 Mac 用户权限运行，令牌保存在本机钥匙串。

Mac 运行时每 15 分钟复查。返回的修改沿用目标和数据点 ID。更早的数据点、超出窗口的更新和删除可能遗漏。失败时不写入。更换账号或令牌后需重新连接，修改用户名会启用新的账号标识。在「已安装」中停止采集，并到 Beeminder 重置令牌。已保存的记录会保留。
