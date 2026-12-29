# Zoho Mail & Calendar

Connect your own **US data center (.com)** account. Select one or more personal feeds. Each selected feed needs only the read scopes below. The worker skips organization directories, shared calendars, group tasks, group notes, attachments and message bodies.

| Feed | Saved each run | OAuth scopes |
| --- | --- | --- |
| [Mail](https://www.zoho.com/mail/help/api/get-emails-list.html) | Latest 50 inbox messages in your Zoho mailbox, subject, sender and received time | `ZohoMail.accounts.READ,ZohoMail.folders.READ,ZohoMail.messages.READ` |
| [Calendar](https://www.zoho.com/calendar/help/api/get-events-list.html) | Your own default calendar, from seven days ago through 14 days ahead. Title, start and end only | `ZohoCalendar.calendar.READ,ZohoCalendar.event.READ` |
| [Tasks](https://www.zoho.com/mail/help/api/get-all-group-or-personal-tasks.html) | First 100 personal tasks, title, status, due date, description and last change | `ZohoMail.tasks.READ` |
| [Notes](https://www.zoho.com/mail/help/api/get-all-notes.html) | Latest 50 personal notes, title, content and last change | `ZohoMail.notes.READ` |

1. In [Zoho API Console](https://api-console.zoho.com/), create a Self Client. Use [authorization code flow](https://www.zoho.com/developer/oauth/self-client/authorization-code-flow.html). Join the scopes for your selection with commas. Exchange the short-lived code for a refresh token once with Zoho Accounts. Keep credentials out of URLs and shell history.
2. In **Connectors → PersonOS Hub**, inspect the [Python worker](../../shared/zoho/collect.py), install **Zoho Mail & Calendar** and choose **Connect**. The worker runs with your user permissions. Enter your client ID, client secret and **refresh token**, choose the matching feeds and set a stable label unique to this account. Credentials stay in Mac Keychain.
3. The Mac checks every 15 minutes while running. Each run [refreshes once](https://www.zoho.com/developer/oauth/web-server-apps/refresh-access-token.html) at accounts.zoho.com and sends the temporary token only to mail.zoho.com or calendar.zoho.com as needed. The worker never follows redirects. Any failed read discards this run. Reconnect if the grant expires or you change accounts.

Retries reuse record IDs. Calendar occurrences include start time in their ID, so a rescheduled occurrence can leave its old copy. Older edits may fall outside these windows. Stop in **Installed** and revoke the grant in Zoho Accounts. Saved records remain, including upstream deletions. [Manifest](connector.json)

## 中文指南

仅支持 **美国数据中心（.com）** 的本人账号。可单独勾选下列项目，所需的只读权限见上表。插件跳过组织通讯录、共享日历、群组任务、群组笔记、附件和邮件正文。

- 邮件读取 Zoho 主邮箱收件箱最近 50 封的主题、发件人和收件时间。
- 日程读取本人默认日历中七天前至未来十四天的标题和起止时间。
- 任务读取前 100 条个人任务的标题、状态、截止日期、说明和更新时间。
- 笔记读取最近 50 条个人笔记的标题、内容和更新时间。

1. 在 [Zoho API 控制台](https://api-console.zoho.com/)创建 Self Client。按[授权码流程](https://www.zoho.com/developer/oauth/self-client/authorization-code-flow.html)，把上表中需要的权限用逗号连接，生成一次性授权码并向 Zoho 换取刷新令牌。避免在网址和命令行历史中留下凭证。
2. 在「连接器 → PersonOS Hub」查看[插件代码](../../shared/zoho/collect.py)，安装 **Zoho Mail & Calendar** 后点「连接」。插件以当前用户权限执行。填写 Client ID、Client Secret 和 **Refresh Token**，勾选已授权项目，并为账号指定固定且不重复的代号。凭证保存在 Mac 钥匙串。
3. Mac 运行时每 15 分钟检查一次。每轮仅向 accounts.zoho.com [换取一次访问令牌](https://www.zoho.com/developer/oauth/web-server-apps/refresh-access-token.html)，然后按需访问 mail.zoho.com 或 calendar.zoho.com，不跟随重定向。任何一次读取失败都会丢弃本轮结果。失去授权或切换账号时请重新连接。

重复采集沿用记录 ID。日程按场次区分，改期后原场次可能保留。超出窗口的更新可能遗漏。在「已安装」中停止采集，并到 Zoho Accounts 撤销授权。已保存的记录会保留，包括来源已删除的记录。[安装清单](connector.json)
