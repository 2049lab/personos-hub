# Dropbox Live

Periodically capture the names and modification times of the 100 most recently modified files **directly inside the authorized root**. No file contents, paths, sharing links, subfolders or deleted items are saved.

1. Create your own [Dropbox app](https://www.dropbox.com/developers/apps). Choose **App folder** for a dedicated folder. **Full Dropbox** grants broader access and makes the account root the starting point. Use only `account_info.read` and `files.metadata.read`.
2. Complete the [authorization code flow](https://developers.dropbox.com/oauth-guide) with `token_access_type=offline`. Use your trusted OAuth client to exchange the code for a refresh token. An access token alone cannot renew access.
3. Review the [worker](../../shared/directmedia/directmedia.py) and [manifest](connector.json). It runs with your Mac user permissions. Install **Dropbox Live** in PersonOS Hub. Choose **Connect** and enter the app key as Client ID, app secret as Client Secret, and refresh token. The host keeps these values in Keychain. The worker renews access before each run.

The worker reads the current account and [root listing](https://developers.dropbox.com/dbx-file-access-guide) in at most six pages of about 500 entries each. If more pages remain, a request fails or access is revoked, no partial batch is published. Prefer a smaller app folder. Each run rereads the listing. Edits and renames reuse the account and file ID. Intermediate versions can be missed. Reconnect to switch accounts. Stop in **Installed** and revoke the app in Dropbox. Saved records require separate deletion.

## 中文指南

定时记录授权根目录**直属文件**中最近修改的 100 个文件名与服务端修改时间。不保存内容、路径、分享链接、子目录或已删除项目。

1. 创建自己的 [Dropbox 应用](https://www.dropbox.com/developers/apps)。建议选 **App folder**，只授权专用应用文件夹。若选择 **Full Dropbox**，权限更广，起点为账号根目录。仅需 `account_info.read` 和 `files.metadata.read`。
2. 通过可信的 OAuth 客户端完成[授权码流程](https://developers.dropbox.com/oauth-guide)，在授权请求中指定 `token_access_type=offline`，再用授权码换取刷新令牌。仅有短期访问令牌无法续期。
3. 检查[代码](../../shared/directmedia/directmedia.py)和[清单](connector.json)。插件以当前 Mac 用户权限运行。在 PersonOS Hub 安装 **Dropbox Live**，点「连接」，依次填写 App key、App secret 和刷新令牌。宿主存入钥匙串，每轮自动续期。

每次读取当前账号及[根目录列表](https://developers.dropbox.com/dbx-file-access-guide)，最多六页，每页约 500 项。超过范围、请求失败或授权失效时不写入不完整批次，建议使用较小的应用文件夹。同一账号按文件 ID 去重，修改或重命名沿用原 ID，可能漏掉中间版本。切换账号需重新连接。在「已安装」停用并在 Dropbox 撤销授权，已保存的记录需单独删除。
