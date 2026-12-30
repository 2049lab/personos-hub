[PersonOS Hub](../../README.md) · [Worker](collect.py) · [Manifest](connector.json) · [简体中文](#中文指南)

# Gmail

PersonOS saves the **subject and received time, with optional sender** of messages that enter your Inbox.

1. Sign in to the [Google Workspace CLI](https://github.com/googleworkspace/cli) on your Mac. The [Gmail metadata permission](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/get) is enough.
2. In **Connectors → PersonOS Hub**, install **Gmail**, choose **Connect** and enter the primary email address of that account.
3. PersonOS starts with the past seven days in your Inbox. While running, it checks for new arrivals every 15 minutes and processes backlogs in batches.

PersonOS resumes from the last saved [Gmail change](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.history/list). If Gmail retires that history, PersonOS scans the Inbox from one day before the last successful check. Matching by message ID lets it pick up distinct messages that arrived in the same second.

## 中文指南

邮件进入收件箱后，PersonOS 会保存**主题和收件时间，可选保存发件人**。

1. 在 Mac 上登录 [Google Workspace CLI](https://github.com/googleworkspace/cli)，授权读取 [Gmail 邮件元数据](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/get)。
2. 在「连接器 → PersonOS Hub」安装 **Gmail**，点「连接」，填写该账号的主邮箱地址。
3. 首次同步收件箱最近 7 天的邮件。PersonOS 运行时每 15 分钟检查一次，新邮件较多时会分批同步。

同步中断后，PersonOS 会从上次保存的 [Gmail 变更记录](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.history/list)继续。变更记录过期时，会从上次成功检查的前一天开始补采收件箱。每封邮件按 ID 去重，同一秒收到的多封邮件会分别保存。
