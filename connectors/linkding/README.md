[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# linkding

Track what you save for later and what you archive on your own linkding server. The Mac reads your active and archived lists, including your own shared bookmarks. It never opens bookmarked pages.

## Connect

1. In linkding settings, copy your [personal API token](https://linkding.link/api/). This token may allow changes. The [reader](account_scope.py) only makes GET requests.
2. In **Connectors → PersonOS Hub**, review the [HTTPS client](../../shared/instances/endpoint.py) and reader, install **linkding** and choose **Connect**. Python runs with your user permissions.
3. Enter the HTTPS base address and a stable account label in separate fields on build 23. On build 22 join them with `#`, for example `https://bookmarks.example.org/library#gardener`. Include a path prefix only when your instance uses one. Omit `/api`. Paste the token in the separate credential field. The Mac stores it in Keychain.

Use 1–64 ASCII letters, digits, periods, underscores or hyphens for the label. Start with a letter or digit. The label stays on the Mac and separates account identities at this address. The profile API exposes preferences without a user ID. The label cannot verify who is signed in. Keep it when rotating a token. **Use a new label if you change accounts.** Verify the server address before sending any credential.

## What is saved

During scheduled checks, the reader requests bookmarks modified in the last 30 days, up to three pages of 100 entries each from both the active and archived lists. Each saved entry includes a title, hostname, modification time and marks for archive and read-later status. Clearing the read-later flag does not establish that you read the page. The reader skips non-web links and URLs containing credentials. It discards paths, query strings, notes, tags, thumbnails and archived content. The title itself may contain private details.

A stable bookmark ID keeps changes on one record across archive moves. Changes outside the window, beyond page limits or during a scan can be missed. An access error or invalid batch publishes nothing. Stop collection in PersonOS or revoke the token in linkding. Removing a bookmark upstream or stopping collection leaves saved records in PersonOS.

## 中文指南

### linkding 书签

在 linkding 设置中复制[个人 API 令牌](https://linkding.link/api/)。该令牌也可能允许写入，采集器只发出 GET 请求。在 Mac 的「连接器 → PersonOS Hub」查看[采集代码](account_scope.py)和[连接方式](../../shared/instances/endpoint.py)，安装 linkding 并连接。Python 以当前用户权限运行。

构建版本 23 请分别填写 HTTPS 实例地址和固定账号代号。使用版本 22 时，在账号栏用 `#` 连接两项，例如 `https://bookmarks.example.org/library#gardener`。实例部署在子路径时保留该路径，省略 `/api`。确认服务器地址无误后，将令牌填在独立的凭据栏，Mac 会存入钥匙串。

代号为 1 至 64 个英文字母、数字、点、下划线或短横线，首位须为字母或数字。代号留在本机，不发送给服务器。linkding 个人设置接口不提供用户 ID，代号只用于区分账号，无法核实身份。更换令牌时沿用代号，**切换账号时请更换代号**。

定时检查近 30 天有变化的普通书签和归档书签，两类各取最多 3 页、每页 100 条，包括本人已分享的书签。保存标题、域名、更新时间、归档和待读标记。取消待读不能证明已读完。仅处理未嵌入凭据的网页链接，不打开原网页，不保存网址路径、查询参数、备注、标签、缩略图或归档正文。标题本身可能包含隐私。

同一书签移入或移出归档后会更新原记录。超出时间、页数范围或在同步中途出现的变化可能遗漏。请求失败或批次无效时整批不写入。可在 PersonOS 停止采集或在 linkding 撤销令牌，停止或删除来源书签不会自动删除已存原件。
