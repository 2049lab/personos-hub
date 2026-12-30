[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# Microsoft 365

Install this package in a Mac client with Microsoft sign-in support. Choose **Connect**, enter the application (client) ID for your own [public desktop application](https://learn.microsoft.com/en-us/entra/identity-platform/scenario-desktop-app-registration), and select only the feeds you want. In Microsoft Entra, enable public client flows and select the account type you plan to use.

Use the code displayed on your Mac to [sign in with Microsoft](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-device-code). The client requests User.Read, offline_access and the permissions for your selected feeds. It stores the refresh token in Keychain.

| Optional feed | Read permission | What PersonOS saves |
| --- | --- | --- |
| [Outlook Inbox](https://learn.microsoft.com/en-us/graph/api/message-delta) | Mail.ReadBasic | Subject and received time, with optional sender name |
| [Calendar](https://learn.microsoft.com/en-us/graph/api/user-list-calendarview) | Calendars.ReadBasic | Up to 100 upcoming occurrences in the next 14 days, subject and UTC times |
| [Contacts](https://learn.microsoft.com/en-us/graph/api/user-list-contacts) | Contacts.Read | Up to 100 names and modification times in the default folder |
| [OneDrive](https://learn.microsoft.com/en-us/graph/api/driveitem-list-children) | Files.Read | Names and modification times for up to 100 files in the root folder |
| [OneNote](https://learn.microsoft.com/en-us/graph/api/onenote-list-pages) | Notes.Read | Up to 50 page titles and modification times |
| [To Do](https://learn.microsoft.com/en-us/graph/api/todotasklist-list-tasks) | Tasks.Read | Up to 100 task titles and statuses in the default list |
| [Teams](https://learn.microsoft.com/en-us/graph/api/chat-list-messages) | Chat.Read | Up to 50 recent text messages in one selected chat, work or school accounts only |
| [Planner](https://learn.microsoft.com/en-us/graph/api/planneruser-list-tasks) | Tasks.Read | Up to 100 assigned tasks, progress and creation times, work or school accounts only |

PersonOS checks the selected feeds every 15 minutes while running. Outlook starts with the past seven days in your Inbox. [Microsoft Graph delta](https://learn.microsoft.com/en-us/graph/delta-query-messages) then delivers new mail in pages. After time offline, PersonOS resumes from the last saved page and matches messages by their [immutable IDs](https://learn.microsoft.com/en-us/graph/outlook-immutable-id).

Disconnecting clears local credentials and keeps your saved records. Reconnect to change the selected feeds. You can revoke the app in Microsoft account settings.

## 中文指南

在 Microsoft Entra 注册桌面应用，启用公共客户端流并选择账号类型。在 PersonOS 点击**连接**，填写应用 ID，勾选要同步的项目，再用 Mac 显示的设备码登录微软账号。刷新令牌保存在本机钥匙串中。

PersonOS 运行时每 15 分钟检查一次。Outlook 首次同步收件箱最近 7 天的邮件，保存主题和收件时间，可选保存发件人姓名。之后按页同步新邮件，离线后从上次保存的位置继续，按邮件 ID 去重。

还可选择未来两周的日程和默认待办列表。通讯录、OneDrive 和 OneNote 仅保存默认通讯录中的姓名、根目录文件名、笔记页面标题及各自的修改时间。工作或学校账号还可选一个 Teams 聊天的最近 50 条消息和分配给本人的 Planner 任务。各项权限和上限见上表。

断开连接会清除本机凭证，保留已保存的记录。重新连接可调整范围。可在 Microsoft 账号中撤销授权。
