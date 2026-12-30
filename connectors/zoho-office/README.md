# Zoho Mail & Calendar

Connect your own **US data center (.com)** account. Select one or more personal feeds and grant the matching read scopes.

| Feed | What PersonOS saves | OAuth scopes |
| --- | --- | --- |
| [Mail](https://www.zoho.com/mail/help/api/get-emails-list.html) | Subject and received time, with optional sender for messages in your primary Zoho Inbox | `ZohoMail.accounts.READ,ZohoMail.folders.READ,ZohoMail.messages.READ` |
| [Calendar](https://www.zoho.com/calendar/help/api/get-events-list.html) | Your own default calendar, from seven days ago through 14 days ahead. Title, start and end only | `ZohoCalendar.calendar.READ,ZohoCalendar.event.READ` |
| [Tasks](https://www.zoho.com/mail/help/api/get-all-group-or-personal-tasks.html) | First 100 personal tasks, title, status, due date, description and last change | `ZohoMail.tasks.READ` |
| [Notes](https://www.zoho.com/mail/help/api/get-all-notes.html) | Latest 50 personal notes, title, content and last change | `ZohoMail.notes.READ` |

1. In [Zoho API Console](https://api-console.zoho.com/), create a Self Client. Use [authorization code flow](https://www.zoho.com/developer/oauth/self-client/authorization-code-flow.html). Join the scopes for your selection with commas. Exchange the short-lived code for a refresh token once with Zoho Accounts. Keep credentials out of URLs and shell history.
2. In **Connectors → PersonOS Hub**, inspect the [Python worker](../../shared/zoho/collect.py), install **Zoho Mail & Calendar** and choose **Connect**. The worker runs with your user permissions. Enter your client ID, client secret and **refresh token**, choose the matching feeds and set a stable label unique to this account. Credentials stay in Mac Keychain.
3. The Mac checks every 15 minutes while running. Each run [refreshes once](https://www.zoho.com/developer/oauth/web-server-apps/refresh-access-token.html) at accounts.zoho.com and sends the temporary token only to mail.zoho.com or calendar.zoho.com as needed.

**Inbox sync** starts with the past seven days. After time offline, the Mac resumes from its last successful sync and reads the backlog in batches. It rechecks the preceding hour and uses Zoho message IDs to distinguish emails that arrived at the same time. The Mac saves progress after importing all selected feeds in each batch.

To stop syncing, open **Installed** and revoke the grant in Zoho Accounts. PersonOS keeps the records already saved. [Manifest](connector.json)

## 中文指南

连接你在 **美国数据中心（.com）** 的 Zoho 账号。勾选要同步的项目，按上表授予对应的只读权限。

- 邮件保存 Zoho 主邮箱收件箱里每封邮件的主题和收件时间，可选保存发件人。
- 日程读取本人默认日历中七天前至未来十四天的标题和起止时间。
- 任务读取前 100 条个人任务的标题、状态、截止日期、说明和更新时间。
- 笔记读取最近 50 条个人笔记的标题、内容和更新时间。

1. 在 [Zoho API 控制台](https://api-console.zoho.com/)创建 Self Client。按[授权码流程](https://www.zoho.com/developer/oauth/self-client/authorization-code-flow.html)，把上表中需要的权限用逗号连接，生成一次性授权码并向 Zoho 换取刷新令牌。避免在网址和命令行历史中留下凭证。
2. 在「连接器 → PersonOS Hub」查看[插件代码](../../shared/zoho/collect.py)，安装 **Zoho Mail & Calendar** 后点「连接」。插件以当前用户权限执行。填写 Client ID、Client Secret 和 **Refresh Token**，勾选已授权项目，并为账号指定固定且不重复的代号。凭证保存在 Mac 钥匙串。
3. Mac 运行时每 15 分钟检查一次。每轮向 accounts.zoho.com [换取一次访问令牌](https://www.zoho.com/developer/oauth/web-server-apps/refresh-access-token.html)，然后按需访问 mail.zoho.com 或 calendar.zoho.com。

**收件箱首次同步最近 7 天的邮件。** Mac 恢复联网后，从上次成功同步的时间开始分批补收。每次向前多查 1 小时，按 Zoho 邮件 ID 去重，同一时刻收到的多封邮件分别保存。每批所选项目全部导入后，Mac 才会保存新进度。

在「已安装」中停止采集，并到 Zoho Accounts 撤销授权。PersonOS 会保留已保存的记录。[安装清单](connector.json)
