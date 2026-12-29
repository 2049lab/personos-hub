# WhatsApp

A chat text export, chat name, local time zone and date order. Choose a completed export. PersonOS checks that file for changes every minute. Export again to add new records.

Open **Connectors → PersonOS Hub**, select **WhatsApp**, review the [worker](../../shared/snapshots/local.py), install and choose **Connect**. This Python plugin runs with your user permissions. Stop collection in **Installed**. Saved records remain.

[Setup and limits](../task-feed/local.md) · [Manifest](connector.json)

## 中文指南

聊天 TXT 导出、会话名及日期顺序，使用本机时区。选择已经导出的文件。客户端每分钟检查一次文件变化。要补充新记录，请再次从原应用导出到同一路径。

在「连接器 → PersonOS Hub」找到 **WhatsApp**，检查[插件代码](../../shared/snapshots/local.py)后安装，点「连接」完成配置。Python 插件以当前用户权限执行。可在「已安装」中停止采集，已保存的记录会保留。

[配置步骤和限制](../task-feed/local.md) · [安装清单](connector.json)
