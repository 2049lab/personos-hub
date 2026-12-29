# Wrike

Generate your own [permanent token](https://developers.wrike.com/docs/oauth-20-authorization) for an account on `www.wrike.com`. This token grants full account access and does not expire. The worker only reads [your contact](https://developers.wrike.com/reference/getcontactsempty) and [assigned tasks](https://developers.wrike.com/reference/gettasksempty). Other data centers are unsupported.

Checks the 100 most recently updated tasks assigned to you. Saves task ID, title, status, importance and update time. Includes returned completed tasks. Descriptions, comments, attachments and other assignee details are excluded.

In **Connectors → PersonOS Hub**, review the [Python worker](../../shared/workaccounts/workaccounts.py) and [manifest](connector.json), install **Wrike** and choose **Connect**. It runs as your Mac user. The Mac stores the credential in Keychain.

Every 15 minutes the worker checks one page again. Returned edits reuse record IDs. Older or removed items may fall outside the page and remain saved. A failed run publishes nothing. Reconnect after expiry or to change accounts. Stop in **Installed** and revoke the credential at the provider.

## 中文指南

为 `www.wrike.com` 上的个人账号生成[永久令牌](https://developers.wrike.com/docs/oauth-20-authorization)。此令牌可访问账号全部数据且不会过期。插件只读[本人资料](https://developers.wrike.com/reference/getcontactsempty)和[负责的任务](https://developers.wrike.com/reference/gettasksempty)。不支持其他数据中心。

检查分配给本人的最近更新的 100 条任务，包括返回的已完成任务。保存任务 ID、标题、状态、重要程度和更新时间。跳过描述、评论、附件及其他负责人的信息。

在「连接器 → PersonOS Hub」查看 [Python 插件代码](../../shared/workaccounts/workaccounts.py)和[安装清单](connector.json)，安装 **Wrike** 后点「连接」。插件以当前 Mac 用户权限运行，凭证保存在本机钥匙串。

每 15 分钟重新检查一页。返回的修改沿用原记录 ID，超出页面或已移除的旧记录会保留。失败时不写入。凭证失效或需要切换账号时请重新连接。在「已安装」中停止采集，并在服务端撤销凭证。
