# Miniflux Hosting

Reads up to 150 starred entries ordered by latest status change. Saves title, feed name, author, read status, source link and change time. This timestamp can also reflect another status change after starring. The API may include HTML and feed settings in its response. Neither is saved. Saved links omit credentials, queries and fragments.

Sign in to the official [hosted reader](https://reader.miniflux.app/), then choose **Settings → API Keys → Create a new API key**. Create a separate key for PersonOS. It can also authorize writes. Use this connector only for Miniflux Hosting. Self-hosted instances are unsupported.

In **Connectors → PersonOS Hub**, review the [Python worker](../../shared/reading/collect.py), install **Miniflux Hosting** and select **Connect**. The worker runs with your user permissions. The Mac stores the credential in Keychain. It sends read-only requests to the official service and scopes records by the authenticated account ID.

While running, the Mac checks up to three pages of 50 items every 15 minutes. Stable item IDs prevent duplicate copies. Older changes outside the window can be missed. A failed run publishes nothing. Stop in **Installed** and revoke the credential at the service. Saved items remain even after deletion upstream.

[Authentication](https://miniflux.app/docs/api.html) · [API reference](https://github.com/miniflux/v2/blob/main/internal/api/README.md) · [Manifest](connector.json)

## 中文指南

按状态变更时间倒序读取最多 150 篇星标文章。保存标题、订阅源名称、作者、已读状态、来源链接及变更时间。标星后变更阅读状态也可能更新这个时间。接口可能返回 HTML 正文和订阅设置，插件不会保存这些字段。保存的链接不包含登录凭据、查询参数或片段。

登录[官方托管版](https://reader.miniflux.app/)，通过「Settings → API Keys → Create a new API key」为 PersonOS 单独创建密钥。密钥也可用于写入。此插件仅支持官方托管服务，不支持自建服务器。

在「连接器 → PersonOS Hub」查看 [Python 插件](../../shared/reading/collect.py)，安装 **Miniflux Hosting** 后点「连接」。插件以当前用户权限运行，凭据保存在本机钥匙串。插件只向官方服务发送读取请求，按接口返回的账号 ID 区分账号。

Mac 运行时每 15 分钟复查最多三页，每页 50 项，按原始条目 ID 去重。超出范围的变更可能遗漏。采集失败时不会写入本轮数据。在「已安装」中停止采集，并在服务端撤销凭据。上游删除内容后，已保存的记录仍会保留。

[授权说明](https://miniflux.app/docs/api.html) · [官方接口](https://github.com/miniflux/v2/blob/main/internal/api/README.md) · [安装清单](connector.json)
