# Karakeep Cloud

Checks the 150 newest unarchived bookmarks. Saves only links, with their title, manually added tags and creation time. Skips text notes, files, generated tags, summaries and archived bookmarks. It never fetches linked pages or attachments. Saved links omit credentials, queries and fragments.

Create a dedicated API key in [Karakeep Cloud settings](https://cloud.karakeep.com/). If scope controls are available, select only `users:read` and `bookmarks:read`. Unrestricted keys can also authorize writes. This connector supports the hosted service at cloud.karakeep.com only. It checks each bookmark against your user ID.

In **Connectors → PersonOS Hub**, review the [Python worker](../../shared/reading/collect.py), install **Karakeep Cloud** and select **Connect**. The worker runs with your user permissions. The Mac stores the credential in Keychain. It sends read-only requests to the official service and scopes records by the authenticated account ID.

While running, the Mac checks up to three pages of 50 items every 15 minutes. Stable item IDs prevent duplicate copies. Older changes outside the window can be missed. A failed run publishes nothing. Stop in **Installed** and revoke the credential at the service. Saved items remain even after deletion upstream.

[Authentication](https://docs.karakeep.com/integrations/command-line/) · [API reference](https://github.com/karakeep-app/karakeep/blob/main/packages/open-api/karakeep-openapi-spec.json) · [Manifest](connector.json)

## 中文指南

查看最新 150 条未归档收藏。仅保存链接类收藏的标题、手动添加的标签、链接及创建时间。跳过文本笔记、文件、自动标签、摘要和已归档内容。不会打开链接或下载附件。保存的链接不包含登录凭据、查询参数或片段。

在 [Karakeep Cloud](https://cloud.karakeep.com/) 设置中创建专用 API 密钥。如可选择权限，只勾选 `users:read` 与 `bookmarks:read`。未限制权限的密钥也能执行写入。插件仅支持官方托管域名 cloud.karakeep.com，并逐条核对收藏是否属于当前账号。

在「连接器 → PersonOS Hub」查看 [Python 插件](../../shared/reading/collect.py)，安装 **Karakeep Cloud** 后点「连接」。插件以当前用户权限运行，凭据保存在本机钥匙串。插件只向官方服务发送读取请求，按接口返回的账号 ID 区分账号。

Mac 运行时每 15 分钟复查最多三页，每页 50 项，按原始条目 ID 去重。超出范围的变更可能遗漏。采集失败时不会写入本轮数据。在「已安装」中停止采集，并在服务端撤销凭据。上游删除内容后，已保存的记录仍会保留。

[授权说明](https://docs.karakeep.com/integrations/command-line/) · [官方接口](https://github.com/karakeep-app/karakeep/blob/main/packages/open-api/karakeep-openapi-spec.json) · [安装清单](connector.json)
