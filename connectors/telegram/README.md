# Telegram

Choose a Telegram Desktop JSON export. To import only one chat, export that chat separately. If you select a full archive, the plugin reads ordinary text messages from every chat in `chats.list` except verification code chats. It skips service events and attachments. PersonOS checks the file every minute. Export again to the same path to add new messages.

Open **Connectors → PersonOS Hub**, select **Telegram**, review the [worker](../../shared/snapshots/local.py), install and choose **Connect**. This Python plugin runs with your user permissions. Stop collection in **Installed**. Saved records remain.

[Setup and limits](../task-feed/local.md) · [Manifest](connector.json)

## 中文指南

选择 Telegram Desktop 导出的 JSON 文件。只想导入一个会话时，请单独导出该会话。选择完整导出文件时，插件会读取 `chats.list` 中除验证码专用会话外所有会话的普通文字消息，跳过系统事件和附件。客户端每分钟检查一次文件变化。要补充新消息，请重新导出到同一路径。

在「连接器 → PersonOS Hub」找到 **Telegram**，检查[插件代码](../../shared/snapshots/local.py)后安装，点「连接」完成配置。Python 插件以当前用户权限执行。可在「已安装」中停止采集，已保存的记录会保留。

[配置步骤和限制](../task-feed/local.md) · [安装清单](connector.json)
