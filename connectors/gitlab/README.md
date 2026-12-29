# GitLab

Track your assigned issues, merge requests you opened and merge requests that list you as a reviewer. Includes closed and merged work on **GitLab.com** or **GitLab Self-Managed**. A reviewer assignment alone cannot tell you whether a review is still pending.

## Connect

1. In **Connectors → PersonOS Hub**, install **GitLab** and choose **Connect**. Review the [worker](collect.py), [instance validation](gitlab_instance.py), [HTTPS client](../../shared/snapshots/apps.py) and [publisher](../../shared/snapshots/publish.py). Python runs with your user permissions.
2. Choose the instance before entering a token. Keep the GitLab.com default or select the self-managed option and enter its HTTPS root, for example `https://git.example.org:8443/team/gitlab`. **If there is no server picker, update the Mac app before entering a self-managed token.** Older hosts default to GitLab.com.
3. On that instance, create a [personal access token](https://docs.gitlab.com/user/profile/personal_access_tokens/) with only [`read_api`](https://docs.gitlab.com/security/tokens/access_token_scopes/). This scope grants broader read access than the worker uses. The Mac stores the token in Keychain. Reconnect after upgrading, switching instances or rotating a token.

Use a trusted DNS name or IPv4 address, an optional port and the installation [subpath](https://docs.gitlab.com/omnibus/settings/configuration/#configure-a-relative-url-for-gitlab) if needed. Omit project paths, `/api/v4`, embedded credentials, queries and fragments. The Python runtime must trust the server certificate. The worker sends authenticated GET requests only to the selected instance and rejects redirects.

## What gets saved

Every 15 minutes while the Mac host is available, the worker checks the [current user](https://docs.gitlab.com/api/users/#retrieve-the-current-user) and reads three separate pages. It verifies [issue assignees](https://docs.gitlab.com/api/issues/), [merge request authors and reviewers](https://docs.gitlab.com/api/merge_requests/) against the user ID. Self-managed installations use the reviewer ID filter for compatibility. Each page covers the 100 most recently updated items across all states. Busy accounts can miss changes outside these windows.

The snapshot stores an account hash, ID, title, role, state, update time and merge time when applicable. Titles may contain private information. Descriptions, source code, comments and item URLs are omitted. GitLab.com account and issue IDs stay unchanged. Self-managed identities include the instance, port, subpath and user ID. Merge requests use `mr:<id>` and appear once even when both roles match. Edits update the same record. A failed request or inconsistent response stops the entire batch.

Stop collection in **Installed**. Revoke the token on the instance when no longer needed. Imported records remain.

[Manifest](connector.json) · [Offline tests](../../tests/test_gitlab.py) · [Standalone script for GitLab.com issues only](../task-feed/apps.md)

## 中文指南

在 GitLab.com 或自建 GitLab 上采集分配给你的 Issue、你发起的合并请求，以及指定你评审的合并请求。包含已关闭和已合并的工作。评审人身份不代表仍待你处理。

1. 在「连接器 → PersonOS Hub」检查[插件代码](collect.py)和[实例校验逻辑](gitlab_instance.py)，安装 **GitLab** 后点「连接」。Python 插件以当前用户权限运行。
2. 先选实例，再填令牌。使用 GitLab.com 时保留默认值。选择「自建 GitLab」后填写 HTTPS 根地址，例如 `https://git.example.org:8443/team/gitlab`。**如果界面没有服务器选项，请先升级 Mac 客户端，再填写自建实例令牌。** 旧客户端默认连接 GitLab.com。
3. 在对应实例创建仅有 [`read_api` 权限](https://docs.gitlab.com/security/tokens/access_token_scopes/)的个人访问令牌。令牌可读取的范围大于插件实际采集范围。Mac 将令牌保存在钥匙串。升级插件、更换实例或轮换令牌后需重新连接。

支持域名或标准 IPv4 地址，可包含端口和安装子路径。请勿填写项目路径、`/api/v4`、账号密码、查询参数或片段。Python 运行环境需要信任服务器证书。插件只向选定实例发起带令牌的只读请求，遇到重定向即停止。

Mac 客户端运行时每 15 分钟检查一次。每次先确认当前用户，再分别读取三类工作中最近更新的 100 条，逐条核对身份。高频更新时可能漏掉窗口之外的变化。保存账号摘要、标识、标题、角色、状态、更新时间和合并时间，略过描述、源码、评论及条目链接。标题也可能含有隐私。

GitLab.com 沿用原账号和 Issue 标识。自建实例按主机、端口、安装子路径和用户 ID 隔离。合并请求用 `mr:<id>`，多重身份只记一次。修改后更新同一条记录。任一路读取失败或响应不一致都会停止本批写入。

可在「已安装」中停止采集，不再使用时请在对应实例撤销令牌。已导入的记录会保留。[独立脚本](../task-feed/apps.md)仍仅读取 GitLab.com 分配给本人的 Issue。
