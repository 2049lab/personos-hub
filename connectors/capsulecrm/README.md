# Capsule CRM

Create a personal token in [My Preferences → API Authentication Tokens](https://developer.capsulecrm.com/v2/overview/authentication). In **PersonOS Hub**, install **Capsule CRM**, choose **Connect** and enter the token. Your Mac stores it in Keychain.

Every 15 minutes the [collector](collect.py) checks the [signed-in user](https://developer.capsulecrm.com/v2/operations/User) and pages through the workspace’s [open tasks](https://developer.capsulecrm.com/v2/operations/Task) in groups of 100. Your Mac matches each task’s owner ID to your user ID. It saves your task ID, description, status, [due date](https://developer.capsulecrm.com/v2/models/task) and update time. Edits keep the same task ID.

Use **Installed** to disconnect. Revoke the token in Capsule under **My Preferences**.

## 中文指南

在 Capsule 的 [My Preferences → API Authentication Tokens](https://developer.capsulecrm.com/v2/overview/authentication) 创建个人令牌。在 **PersonOS Hub** 安装 **Capsule CRM**，点「连接」并输入令牌。令牌保存在 Mac 钥匙串。

每 15 分钟，[采集器](collect.py)先确认[当前账号](https://developer.capsulecrm.com/v2/operations/User)，再按每页 100 条遍历工作区可见的[待办](https://developer.capsulecrm.com/v2/operations/Task)。Mac 逐条核对负责人，只保存分配给你的任务编号、描述、状态、[截止日期](https://developer.capsulecrm.com/v2/models/task)和更新时间。任务修改后沿用同一编号。

在「已安装」中断开连接，可在 Capsule 的 **My Preferences** 中撤销令牌。
