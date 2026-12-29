# Dart

Copy your personal authentication token from [Dart account settings](https://app.dartai.com/?settings=account), the `DART_TOKEN` described by the [official client](https://github.com/its-dart/dart-tools-py). The token can allow writes. This worker makes only read requests.

Reads [your profile](https://github.com/its-dart/dart-tools-py/blob/main/dart/generated/api/auth/get_me.py) and the first 100 [tasks](https://github.com/its-dart/dart-tools-py/blob/main/dart/generated/api/task/list_tasks.py) assigned to that user ID, latest updates first. Requires a matching assignee name or email. Saves task ID, title, dartboard, status and update time. Skips trash, descriptions, comments and assignee fields. Workspace visibility and default filters apply.

In **Connectors → PersonOS Hub**, review the [Python worker](../../shared/morework/morework.py) and [manifest](connector.json), install **Dart** and choose **Connect**. It runs as your Mac user. The Mac stores the credential in Keychain.

Every 15 minutes the worker checks one page again. Returned edits reuse record IDs. Older or removed items may fall outside the page and remain saved. A failed run publishes nothing. Reconnect after expiry or to change accounts. Stop in **Installed** and revoke the credential at the provider.

## 中文指南

从 [Dart 账号设置](https://app.dartai.com/?settings=account)复制[官方客户端](https://github.com/its-dart/dart-tools-py)所述的个人认证令牌 `DART_TOKEN`。令牌可能允许写入，插件只发读取请求。

只读[本人资料](https://github.com/its-dart/dart-tools-py/blob/main/dart/generated/api/auth/get_me.py)和按本人 ID 筛选、按更新时间倒序排列的首批 100 条[任务](https://github.com/its-dart/dart-tools-py/blob/main/dart/generated/api/task/list_tasks.py)，再次核对负责人姓名或邮箱。保存任务 ID、标题、所属看板、状态及更新时间，跳过回收站、描述、评论和负责人字段。受工作区可见范围与默认筛选影响。

在「连接器 → PersonOS Hub」查看 [Python 插件代码](../../shared/morework/morework.py)和[安装清单](connector.json)，安装 **Dart** 后点「连接」。插件以当前 Mac 用户权限运行，凭证保存在本机钥匙串。

每 15 分钟重新检查一页。返回的修改沿用原记录 ID，超出页面或已移除的旧记录会保留。失败时不写入。凭证失效或需要切换账号时请重新连接。在「已安装」中停止采集，并在服务端撤销凭证。
