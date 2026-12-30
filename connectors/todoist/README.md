# Todoist

Every 15 minutes, the plugin checks up to 100 active tasks and keeps those assigned to you or created by you and still unassigned. It saves the title, up to 4,096 characters of the description, the due date when available and the update time. If the update time is missing, it uses the creation time.

Use your [personal API token](https://www.todoist.com/help/todoist/integrations/find-your-api-token-Jpzx9IIlB). This token can [create tasks](https://developer.todoist.com/). The plugin sends only GET requests to Todoist and stores the token in the Mac Keychain.

Open **Connectors → PersonOS Hub**, select **Todoist**, review the [worker](../../shared/snapshots/apps.py), install and choose **Connect**. This Python plugin runs with your user permissions. Stop collection in **Installed**. Saved records remain.

[Setup and limits](../task-feed/apps.md) · [Manifest](connector.json)

## 中文指南

每 15 分钟检查前 100 项待办，只保留分配给我的任务和由我创建且尚未指派的任务。保存标题、说明前 4096 字、已有的截止日期和更新时间。缺少更新时间时使用创建时间。

填写 Todoist 的[个人 API 令牌](https://www.todoist.com/help/todoist/integrations/find-your-api-token-Jpzx9IIlB)。此令牌也能[创建任务](https://developer.todoist.com/)。插件仅向 Todoist 发送 GET 读取请求，令牌保存在 Mac 钥匙串中。

在「连接器 → PersonOS Hub」找到 **Todoist**，检查[插件代码](../../shared/snapshots/apps.py)后安装，点「连接」完成配置。Python 插件以当前用户权限执行。可在「已安装」中停止采集，已保存的记录会保留。

[配置步骤和限制](../task-feed/apps.md) · [安装清单](connector.json)
