# GitHub

Track the issues you opened and the pull requests you sent, alongside work assigned to you. The Mac collector includes open and closed items, even when your own issue or PR has no assignee.

1. Create a dedicated [fine-grained personal access token](https://github.com/settings/personal-access-tokens/new) with access limited to your intended repositories. The [Issues API](https://docs.github.com/en/rest/issues/issues#list-issues-assigned-to-the-authenticated-user) requires no additional fine-grained permission. Results depend on account access and organization policy.
2. In **Connectors → PersonOS Hub**, review the [GitHub reader](collect.py) and [shared API client](../../shared/snapshots/apps.py), install **GitHub** and choose **Connect**. Reconnect after upgrading to 0.2.0 to authorize both scopes. The Mac stores the token in Keychain. Python runs with your user permissions.
3. Every 15 minutes while running, the collector verifies your account and checks the newest 100 results in each scope. It verifies the author or assignees, merges by GitHub issue ID, then keeps the 100 most recently updated items overall. A failed query prevents publication of the entire run.

Records contain title, issue or PR type, state, your role, update time, link and up to 4,096 description characters. Descriptions may contain private details. Comments, patches and attachments are never requested. Older updates may be missed. Stop collection in **Installed** and revoke the token at GitHub. Saved records remain.

The standalone `apps.py github` command still collects assigned work only. [GitHub Notifications](../githubnotifications/) has a different token requirement.

[Setup and limits](../task-feed/apps.md) · [Manifest](connector.json)

## 中文指南

一起回顾自己发起和分配给自己的 Issue、PR。Mac 采集器会保留开放和已关闭的记录，自己发起但尚未指定负责人的事项也能采到。

1. 创建专用的[细粒度个人令牌](https://github.com/settings/personal-access-tokens/new)，只选择需要的仓库。[GitHub Issues 接口](https://docs.github.com/en/rest/issues/issues#list-issues-assigned-to-the-authenticated-user)无需额外的细粒度权限。可见范围取决于账号权限和组织策略。
2. 在「连接器 → PersonOS Hub」查看 [GitHub 采集代码](collect.py)和[共享接口代码](../../shared/snapshots/apps.py)，安装 **GitHub** 后点「连接」。升级到 0.2.0 后请重新连接，授权采集上述两类事项。Mac 将令牌存入钥匙串。Python 插件以当前用户权限运行。
3. Mac 运行时每 15 分钟核验一次登录账号，两类事项各查询最近更新的 100 条。插件逐条核对作者或负责人，按 GitHub Issue ID 去重，合并后保留最近更新的 100 条。任一路读取失败，本轮都不会写入。

保存标题、类型、状态、本人角色、更新时间、链接和最多 4,096 字符的描述。描述可能包含隐私。插件不会请求评论、代码差异或附件。超出窗口的变更可能遗漏。可在「已安装」中停止采集，并到 GitHub 撤销令牌。已保存的记录会保留。

独立命令 `apps.py github` 仍只读取分配给我的事项。[GitHub Notifications](../githubnotifications/) 的令牌要求另见对应说明。

[配置步骤和限制](../task-feed/apps.md) · [安装清单](connector.json)
