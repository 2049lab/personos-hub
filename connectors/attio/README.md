# Attio

Create a [single-workspace token](https://docs.attio.com/rest-api/guides/authentication) with `task:read`, `object_configuration:read`, `record_permission:read` and `user_management:read`. Enter **your own workspace member UUID** from [workspace members](https://docs.attio.com/rest-api/endpoint-reference/workspace-members/list-workspace-members). The token has workspace access. Check your member ID carefully because it is a user-supplied selection.

The worker checks that [member](https://docs.attio.com/rest-api/endpoint-reference/workspace-members/get-a-workspace-member) and reads the newest 100 [tasks](https://docs.attio.com/rest-api/endpoint-reference/tasks/list-tasks) assigned to that ID. Saves task ID, plain text, creation time, completion status and available deadline. Linked records and other assignee details are excluded.

In **Connectors → PersonOS Hub**, review the [Python worker](../../shared/workaccounts/workaccounts.py) and [manifest](connector.json), install **Attio** and choose **Connect**. It runs as your Mac user. The Mac stores the credential in Keychain.

Every 15 minutes the worker checks one page again. Returned edits reuse record IDs. Older or removed items may fall outside the page and remain saved. A failed run publishes nothing. Reconnect after expiry or to change accounts. Stop in **Installed** and revoke the credential at the provider.

## 中文指南

创建[单工作区令牌](https://docs.attio.com/rest-api/guides/authentication)，只选 `task:read`、`object_configuration:read`、`record_permission:read` 和 `user_management:read`。另填[成员列表](https://docs.attio.com/rest-api/endpoint-reference/workspace-members/list-workspace-members)中**本人的工作区成员 UUID**。令牌可访问整个工作区，成员 ID 由你指定，请核对身份。

插件核对[指定成员](https://docs.attio.com/rest-api/endpoint-reference/workspace-members/get-a-workspace-member)所属工作区，只读指派给该成员、创建时间最近的 100 条[任务](https://docs.attio.com/rest-api/endpoint-reference/tasks/list-tasks)。保存任务 ID、纯文本、创建时间、完成状态和可用的截止日期。跳过关联记录和其他负责人的资料。

在「连接器 → PersonOS Hub」查看 [Python 插件代码](../../shared/workaccounts/workaccounts.py)和[安装清单](connector.json)，安装 **Attio** 后点「连接」。插件以当前 Mac 用户权限运行，凭证保存在本机钥匙串。

每 15 分钟重新检查一页。返回的修改沿用原记录 ID，超出页面或已移除的旧记录会保留。失败时不写入。凭证失效或需要切换账号时请重新连接。在「已安装」中停止采集，并在服务端撤销凭证。
