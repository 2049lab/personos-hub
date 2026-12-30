# Toggl Track

Every 15 minutes, the plugin checks your personal time entries that started and ended in the past seven days. It saves the description, start time, end time and duration.

Use the [personal API token from your Toggl Track profile](https://support.toggl.com/en-us/article/where-is-my-api-key-located-e9ki6p/). This token can [create time entries](https://engineering.toggl.com/docs/track/summary/). The plugin sends only GET requests to Toggl Track and stores the token in the Mac Keychain.

Open **Connectors → PersonOS Hub**, select **Toggl Track**, review the [worker](../../shared/snapshots/services.py), install and choose **Connect**. This Python plugin runs with your user permissions. Stop collection in **Installed**. Saved records remain.

[Setup and limits](../task-feed/services.md) · [Manifest](connector.json)

## 中文指南

每 15 分钟检查一次本人在最近七天内开始并结束的计时记录，保存说明、开始时间、结束时间和持续时长。

填写 Toggl Track [个人资料中的 API 令牌](https://support.toggl.com/en-us/article/where-is-my-api-key-located-e9ki6p/)。此令牌也能[创建计时记录](https://engineering.toggl.com/docs/track/summary/)。插件仅向 Toggl Track 发送 GET 读取请求，令牌保存在 Mac 钥匙串中。

在「连接器 → PersonOS Hub」找到 **Toggl Track**，检查[插件代码](../../shared/snapshots/services.py)后安装，点「连接」完成配置。Python 插件以当前用户权限执行。可在「已安装」中停止采集，已保存的记录会保留。

[配置步骤和限制](../task-feed/services.md) · [安装清单](connector.json)
