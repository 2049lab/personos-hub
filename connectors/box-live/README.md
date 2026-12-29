# Box Live

Read your account’s [100 most recent items](https://developer.box.com/reference/get-recent-items/). For files, save the name, most recent action and time. Previews, opens, uploads, edits and comments are represented by the action alone. No file contents, comment text, sharing links or collaborators are saved.

1. Create your own [Box OAuth 2.0 app](https://developer.box.com/guides/authentication/oauth2/). Grant only [`root_readonly`](https://developer.box.com/guides/api-calls/permissions-and-errors/scopes/). This permits reading all accessible files and folders. The worker uses only the current user ID and recent items.
2. Complete the user authorization flow with your trusted OAuth client and exchange the code for a refresh token. Use a dedicated grant for this Mac. [Box refresh tokens](https://developer.box.com/guides/authentication/tokens/refresh/) are single-use and expire after 60 days.
3. Inspect the [worker](../../shared/directmedia/directmedia.py) and [manifest](connector.json). It runs with your Mac user permissions. Install **Box Live** in PersonOS Hub. Choose **Connect**, then enter Client ID, Client Secret and the unused refresh token. The host keeps them in Keychain. Before reading data, the worker returns the replacement token to the host over a private pipe. Never share this grant with another client.

A retry uses the same account, file, action and interaction time. Box reports only the latest action per item, so some actions can be missed. A failed read saves no file records. If renewal was interrupted before Keychain updated, or the grant expired, authorize again. Reconnect to switch accounts. Stop in **Installed** and revoke the app in Box. Saved records require separate deletion.

## 中文指南

读取本人账号[最近访问的 100 个项目](https://developer.box.com/reference/get-recent-items/)，仅保存文件名、最近动作和时间。动作包括预览、打开、上传、修改、评论。不保存文件内容、评论正文、分享链接或协作者。

1. 创建自己的 [Box OAuth 2.0 应用](https://developer.box.com/guides/authentication/oauth2/)，只授予 [`root_readonly`](https://developer.box.com/guides/api-calls/permissions-and-errors/scopes/)。该权限可读所有可访问的文件和文件夹，插件只请求当前用户 ID 及最近访问列表。
2. 用可信的 OAuth 客户端完成授权并用授权码换取刷新令牌。为此 Mac 单独授权，[Box 刷新令牌](https://developer.box.com/guides/authentication/tokens/refresh/)只能用一次，60 天后失效，不能和其他客户端共用。
3. 检查[代码](../../shared/directmedia/directmedia.py)和[清单](connector.json)。插件以当前 Mac 用户权限运行。在 PersonOS Hub 安装 **Box Live**，点「连接」，填写 Client ID、Client Secret 和未使用过的刷新令牌。宿主存入钥匙串。每轮续期后，插件先通过私有管道把新令牌交给宿主，再读取数据。

同一账号按文件、动作和时间去重。Box 只返回每个项目最近一次动作，可能漏掉中间操作。请求失败时不写入文件记录。如果续期后钥匙串尚未更新就中断，或授权已过期，需重新授权。切换账号需重新连接。在「已安装」停用并在 Box 撤销授权，已保存的记录需单独删除。
