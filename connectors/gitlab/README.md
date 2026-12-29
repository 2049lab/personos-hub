# GitLab

Track issues assigned to you, merge requests you opened and merge requests that list you as a reviewer on **GitLab.com**. Includes closed and merged work. A reviewer assignment does not establish whether your review is still pending.

1. Create a [personal access token](https://docs.gitlab.com/user/profile/personal_access_tokens/) with only [`read_api`](https://docs.gitlab.com/security/tokens/access_token_scopes/). It grants broader read access than this worker uses.
2. In **Connectors → PersonOS Hub**, review the [worker](collect.py), [HTTPS client](../../shared/snapshots/apps.py) and [publisher](../../shared/snapshots/publish.py). Install **GitLab** and choose **Connect**. The Mac stores the token in Keychain. Python runs with your user permissions. Reconnect after upgrading.
3. Stop collection in **Installed**. Revoke the token on GitLab when no longer needed. Imported records remain.

Every 15 minutes while the Mac host is available, the worker verifies the [current user](https://docs.gitlab.com/api/users/#retrieve-the-current-user) and reads one page for each scope. It checks the assignees on [issues](https://docs.gitlab.com/api/issues/) and the author or reviewers on [merge requests](https://docs.gitlab.com/api/merge_requests/). Each page is limited to the 100 most recently updated items across all states. Busy accounts can miss changes beyond these windows.

The snapshot stores an account hash, ID, title, role, state, update time and merge time when applicable. Titles may contain private information. Descriptions, source code, comments and item URLs are omitted. Existing issue IDs are preserved. Merge requests use `mr:<id>` and appear once even when both roles match. Edits update the same record. Switching accounts changes the account hash. A denied request, inconsistent response or expired token prevents the entire batch from being written.

[Manifest](connector.json) · [Offline tests](../../tests/test_gitlab.py) · [Standalone script for issues only](../task-feed/apps.md)

## 中文指南

GitLab.com 每 15 分钟检查一次分配给你的 Issue、你发起的合并请求，以及指定你评审的合并请求。包含已关闭和已合并的工作。评审人身份不代表仍待你处理。

1. 创建仅有 [`read_api` 权限](https://docs.gitlab.com/security/tokens/access_token_scopes/)的个人访问令牌。令牌能读取的范围大于插件实际采集范围。
2. 在「连接器 → PersonOS Hub」查看[插件代码](collect.py)，安装 **GitLab** 后点「连接」。令牌保存在 Mac 钥匙串。Python 插件以当前用户权限运行，升级后需重新连接。
3. 在「已安装」中停止采集，不再使用时可在 GitLab 撤销令牌。已导入的记录会保留。

每次先核对当前账号，再分别读取三类工作中最近更新的 100 条，合计最多 300 条。高频更新时可能漏掉窗口之外的变化。保存账号摘要、标识、标题、角色、状态、更新时间和合并时间，略过描述、源码、评论及条目链接。标题也可能含有隐私。

Issue 沿用原标识，合并请求用 `mr:<id>`，多重身份只记一次。修改后更新同一条记录，切换账号后分开保存。任一请求失败、身份不符、令牌过期或响应冲突都会停止本批写入。[独立脚本](../task-feed/apps.md)仍仅读取本人负责的 Issue。
