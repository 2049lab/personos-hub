# Instapaper

Reads the first 150 items on Home. Saves article, video and social links with the article title, author, reading progress when available, source link and time saved. Skips uploads, private sources, folders, archived bookmarks, annotations and article text. Saved links omit credentials, queries and fragments.

For your own account, [register an application](https://www.instapaper.com/developers/applications/create), open it and choose **Generate access token**. Paste only the access token. The token can also authorize changes and remains valid until revoked or replaced. This worker only reads your [account ID](https://www.instapaper.com/developers/v2/reference/account) and Home list using the v2 API.

In **Connectors → PersonOS Hub**, review the [Python worker](../../shared/reading/collect.py), install **Instapaper** and select **Connect**. The worker runs with your user permissions. The Mac stores the credential in Keychain. It sends read-only requests to the official service and scopes records by the authenticated account ID.

While running, the Mac checks up to three pages of 50 items every 15 minutes. Stable item IDs prevent duplicate copies. Older changes outside the window can be missed. A failed run publishes nothing. Stop in **Installed** and revoke the credential at the service. Saved items remain even after deletion upstream.

[Authentication](https://www.instapaper.com/developers/overview/authentication) · [API reference](https://www.instapaper.com/developers/v2/reference/bookmarks) · [Manifest](connector.json)

## 中文指南

查看 Home 列表的前 150 项，仅保存文章、视频及社交网页书签的标题、作者、可用阅读进度、来源链接和收藏时间。排除上传文件、私有来源、其他文件夹、归档条目、批注及文章正文。保存的链接不包含登录凭据、查询参数或片段。

在 Instapaper [注册应用](https://www.instapaper.com/developers/applications/create)，打开已注册的应用，点 **Generate access token**。仅粘贴本人账号的访问令牌。令牌也可用于写入，撤销或重新生成前持续有效。插件只通过 v2 接口读取[账号 ID](https://www.instapaper.com/developers/v2/reference/account) 和 Home 列表。

在「连接器 → PersonOS Hub」查看 [Python 插件](../../shared/reading/collect.py)，安装 **Instapaper** 后点「连接」。插件以当前用户权限运行，凭据保存在本机钥匙串。插件只向官方服务发送读取请求，按接口返回的账号 ID 区分账号。

Mac 运行时每 15 分钟复查最多三页，每页 50 项，按原始条目 ID 去重。超出范围的变更可能遗漏。采集失败时不会写入本轮数据。在「已安装」中停止采集，并在服务端撤销凭据。上游删除内容后，已保存的记录仍会保留。

[授权说明](https://www.instapaper.com/developers/overview/authentication) · [官方接口](https://www.instapaper.com/developers/v2/reference/bookmarks) · [安装清单](connector.json)
