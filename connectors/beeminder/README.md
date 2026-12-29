# Beeminder

Read goal measurements added or edited over the last seven days from the [Beeminder API](https://api.beeminder.com/). Each entry keeps its measurement time and, when provided, its Beeminder day. These can differ because of a custom deadline. The worker saves goal and point IDs, the goal title or slug, the value and available units. It hashes the returned username to separate accounts.

The worker skips dummy points, initial placeholders outside odometer goals and entries attributed to another user. Entries with no named creator can include automatic measurements. It excludes descriptions, comments and pledge details.

1. Copy your personal **Auth Token** from [Account Settings → Apps & API](https://help.beeminder.com/article/110-apps-and-api). The token can also authorize writes. This worker sends one GET to `www.beeminder.com/api/v1/users/me.json` with `diff_since` and `emaciated=true`. Beeminder requires the personal token in the HTTPS query string. The service may log the URL. The worker never logs the URL or follows redirects.
2. In **Connectors → PersonOS Hub**, review the [worker](../../shared/planning/planning.py) and [manifest](connector.json). Install **Beeminder**, choose **Connect** and enter the token. Python runs with your Mac user permissions. The Mac stores the token in Keychain.

The Mac rechecks every 15 minutes while running. Returned edits reuse goal and point IDs. Updates outside the window and deletions may be missed. An error, a response over 8 MiB or a batch over 2,000 records publishes nothing. Reconnect after switching accounts or replacing a token. A username change starts a new account scope. Stop in **Installed** and regenerate the token in Beeminder. Saved records remain.

## 中文指南

通过 [Beeminder 官方接口](https://api.beeminder.com/)读取近七天新增或修改的目标测量记录。补录时保留原测量时间。自定义截止时间可能改变记录所属日期，接口提供时会一并保存。记录包含目标和数据点 ID、目标标题或短名、数值和可用单位，用用户名的哈希区分账号。

跳过系统虚拟点、里程表类目标以外的初始占位点，以及明确由其他人提交的记录。未标明提交者的记录可能包含设备自动上报的测量值。跳过描述、评论和承诺金额。

1. 在[账号设置 → Apps & API](https://help.beeminder.com/article/110-apps-and-api)复制个人 **Auth Token**。此令牌也能授权写入。插件只向 `www.beeminder.com/api/v1/users/me.json` 发起一次 GET，使用 `diff_since` 和 `emaciated=true` 限制范围。按官方要求，个人令牌放在 HTTPS 查询参数中，服务端可能记录网址。插件不记录网址，也不会跟随重定向。
2. 在「连接器 → PersonOS Hub」检查[插件代码](../../shared/planning/planning.py)和[安装清单](connector.json)，安装 **Beeminder** 后点「连接」并填写令牌。Python 插件以当前 Mac 用户权限运行，令牌保存在本机钥匙串。

Mac 运行时每 15 分钟复查。返回的修改沿用目标和数据点 ID。超出窗口的更新和删除可能遗漏。请求失败、响应超过 8 MiB 或单批超过 2,000 条时整批不写入。更换账号或令牌后需重新连接，修改用户名会启用新的账号标识。在「已安装」中停止采集，并到 Beeminder 重置令牌。已保存的记录会保留。
