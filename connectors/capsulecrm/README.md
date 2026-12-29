# Capsule CRM

Use a personal token from [My Preferences → API Authentication Tokens](https://developer.capsulecrm.com/v2/overview/authentication). The credential can permit wider account access. The worker only requests [the current user](https://developer.capsulecrm.com/v2/operations/User) and [open tasks](https://developer.capsulecrm.com/v2/operations/Task).

The API returns the first 100 visible open tasks, which can include coworkers’ tasks. The Mac filters the response in memory and saves only tasks assigned to your user ID. Saves task ID, description, status, update time and available due date. Descriptions may include customer details. Linked contacts and opportunities are omitted. Completed tasks leave the selection.

In **Connectors → PersonOS Hub**, review the [Python worker](../../shared/morework/morework.py) and [manifest](connector.json), install **Capsule CRM** and choose **Connect**. It runs as your Mac user. The Mac stores the credential in Keychain.

Every 15 minutes the worker checks one page again. Returned edits reuse record IDs. Older or removed items may fall outside the page and remain saved. A failed run publishes nothing. Reconnect after expiry or to change accounts. Stop in **Installed** and revoke the credential at the provider.

## 中文指南

在 [My Preferences → API Authentication Tokens](https://developer.capsulecrm.com/v2/overview/authentication) 创建个人令牌。凭证可能允许更广泛的账号访问，插件只请求[当前用户](https://developer.capsulecrm.com/v2/operations/User)和[待办任务](https://developer.capsulecrm.com/v2/operations/Task)。

接口返回可见的首批 100 条待办，其中可能包含同事任务。Mac 在内存中按当前用户 ID 筛选，只保存分配给本人的任务 ID、描述、状态、更新时间和可用的到期日。描述可能包含客户信息。跳过关联联系人及销售机会，已完成任务会移出采集范围。

在「连接器 → PersonOS Hub」查看 [Python 插件代码](../../shared/morework/morework.py)和[安装清单](connector.json)，安装 **Capsule CRM** 后点「连接」。插件以当前 Mac 用户权限运行，凭证保存在本机钥匙串。

每 15 分钟重新检查一页。返回的修改沿用原记录 ID，超出页面或已移除的旧记录会保留。失败时不写入。凭证失效或需要切换账号时请重新连接。在「已安装」中停止采集，并在服务端撤销凭证。
