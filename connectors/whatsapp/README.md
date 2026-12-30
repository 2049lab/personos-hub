# WhatsApp

Select an exported WhatsApp TXT file, enter the chat name and choose the date order. PersonOS interprets all message times in the Mac time zone captured when you connect. If the export uses a different time zone, messages may appear at the wrong time. PersonOS checks the file every minute. Export again to the same path to add new messages.

Open **Connectors → PersonOS Hub**, select **WhatsApp**, review the [worker](../../shared/snapshots/local.py), install and choose **Connect**. This Python plugin runs with your user permissions. Stop collection in **Installed**. Saved records remain.

[Setup and limits](../task-feed/local.md) · [Manifest](connector.json)

## 中文指南

选择 WhatsApp 已导出的聊天 TXT 文件，填写会话名并选择日期顺序。所有消息均按连接时 Mac 的本机时区解析。如果导出文件使用其他时区，时间线上的消息时间可能有偏差。客户端每分钟检查一次文件变化。要补充新消息，请重新导出到同一路径。

在「连接器 → PersonOS Hub」找到 **WhatsApp**，检查[插件代码](../../shared/snapshots/local.py)后安装，点「连接」完成配置。Python 插件以当前用户权限执行。可在「已安装」中停止采集，已保存的记录会保留。

[配置步骤和限制](../task-feed/local.md) · [安装清单](connector.json)
