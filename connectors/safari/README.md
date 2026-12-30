# Safari

Choose a copy of `Bookmarks.plist` in binary or XML format. Only Reading List entries with an added date are imported. The worker cannot open a Safari export ZIP or an HTML bookmarks file. PersonOS checks the copy every minute. Replace it at the same path to import new entries.

Open **Connectors → PersonOS Hub**, select **Safari**, review the [worker](../../shared/snapshots/history.py), install and choose **Connect**. This Python plugin runs with your user permissions. Stop collection in **Installed**. Saved records remain.

[Setup and limits](../task-feed/history.md) · [Manifest](connector.json)

## 中文指南

请自行准备一份二进制或 XML 格式的 `Bookmarks.plist` 副本。仅导入带添加日期的阅读列表条目，不支持直接打开 Safari 导出的 ZIP 或 HTML 书签。客户端每分钟检查一次所选副本。要导入新条目，请在原路径替换副本。

在「连接器 → PersonOS Hub」找到 **Safari**，检查[插件代码](../../shared/snapshots/history.py)后安装，点「连接」完成配置。Python 插件以当前用户权限执行。可在「已安装」中停止采集，已保存的记录会保留。

[配置步骤和限制](../task-feed/history.md) · [安装清单](connector.json)
