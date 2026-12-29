# GitHub Notifications

Up to 50 notification threads you participate in. Provide a read-only token for this service. The Mac keeps it in Keychain. The plugin checks every 15 minutes.

Open **Connectors → PersonOS Hub**, select **GitHub Notifications**, review the [worker](../../shared/snapshots/services.py), install and choose **Connect**. This Python plugin runs with your user permissions. Stop collection in **Installed**. Saved records remain.

[Setup and limits](../task-feed/services.md) · [Manifest](connector.json)

## 中文指南

你参与的最近 50 个通知线程。需要 classic PAT 的 notifications 权限。使用只读访问令牌，保存在本机钥匙串。每 15 分钟检查一次。

在「连接器 → PersonOS Hub」找到 **GitHub Notifications**，检查[插件代码](../../shared/snapshots/services.py)后安装，点「连接」完成配置。Python 插件以当前用户权限执行。可在「已安装」中停止采集，已保存的记录会保留。

[配置步骤和限制](../task-feed/services.md) · [安装清单](connector.json)
