# Harvest

Every 15 minutes the worker checks your finished time entries from the last seven UTC calendar days, up to 200 per Harvest account. It places each record on the timeline at its last update. Check the work date in the entry to see when the work took place.

Create a dedicated [personal access token](https://help.getharvest.com/api-v2/authentication-api/authentication/authentication/). Its default `all` scope covers all your accounts and can allow writes. The worker sends only GET requests. The Mac stores the token in Keychain.

Open **Connectors → PersonOS Hub**, select **Harvest**, review the [worker](../../shared/snapshots/services.py), install and choose **Connect**. This Python plugin runs with your user permissions. Stop collection in **Installed**. Saved records remain.

[Setup and limits](../task-feed/services.md) · [Manifest](connector.json)

## 中文指南

每 15 分钟检查一次本人近七个 UTC 自然日内已结束的工时记录，每个 Harvest 账号最多 200 条。时间轴按最后更新时间排列，实际工作日期见正文。

创建专用的[个人访问令牌](https://help.getharvest.com/api-v2/authentication-api/authentication/authentication/)。默认的 `all` 权限覆盖你的所有账号，也可能允许写入。插件只发送 GET 请求，令牌保存在 Mac 钥匙串中。

在「连接器 → PersonOS Hub」找到 **Harvest**，检查[插件代码](../../shared/snapshots/services.py)后安装，点「连接」完成配置。Python 插件以当前用户权限执行。可在「已安装」中停止采集，已保存的记录会保留。

[配置步骤和限制](../task-feed/services.md) · [安装清单](connector.json)
