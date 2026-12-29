[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# Microsoft 365

Install this package in a Mac client with Microsoft sign-in support. Choose **Connect**, enter the application (client) ID for your own [public desktop application](https://learn.microsoft.com/en-us/entra/identity-platform/scenario-desktop-app-registration), and select only the feeds you want. Enable public client flows in Microsoft Entra and support the account type you plan to use. Organizations can disable device sign-in. No application secret is required.

The Mac initiates [Microsoft device authorization](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-device-code). Enter only a code displayed by your own Mac in the Microsoft sign-in page. Check the application and account before confirming. The client requests User.Read, offline_access and the selected delegated scopes. It stores the refresh token in Keychain. The worker receives a short-lived Graph access token, an account pin and the selected feeds during each run.

| Optional feed | Read permission | Data retained per check |
| --- | --- | --- |
| [Inbox](https://learn.microsoft.com/en-us/graph/api/mailfolder-list-messages) | Mail.ReadBasic | Up to 50 recent message subjects, senders and received times |
| [Calendar](https://learn.microsoft.com/en-us/graph/api/user-list-calendarview) | Calendars.ReadBasic | Up to 100 upcoming occurrences in the next 14 days, subject and UTC times |
| [Contacts](https://learn.microsoft.com/en-us/graph/api/user-list-contacts) | Contacts.Read | Up to 100 names and modification times in the default folder |
| [OneDrive](https://learn.microsoft.com/en-us/graph/api/driveitem-list-children) | Files.Read | Up to 100 root files and modification times, no file contents |
| [OneNote](https://learn.microsoft.com/en-us/graph/api/onenote-list-pages) | Notes.Read | Up to 50 page titles and modification times |
| [To Do](https://learn.microsoft.com/en-us/graph/api/todotasklist-list-tasks) | Tasks.Read | Up to 100 task titles and statuses in the default list |
| [Teams](https://learn.microsoft.com/en-us/graph/api/chat-list-messages) | Chat.Read | Up to 50 recent text messages in one selected chat. The permission covers your chats. Only archive conversations you may retain. Work or school account required |
| [Planner](https://learn.microsoft.com/en-us/graph/api/planneruser-list-tasks) | Tasks.Read | Up to 100 assigned tasks, progress and creation times, work or school accounts only |

PersonOS checks every 15 minutes while running. A bounded snapshot can miss records outside its window. It does not mirror deletions. Disable unavailable feeds by disconnecting and reconnecting. Disconnect removes the local grant and credentials, preserving imported items. Revoke the application in Microsoft account settings for remote revocation. A worker is executable code. Review the package before granting access.

## 中文指南

安装后填写自己的 Microsoft Entra 公共客户端应用 ID，在应用注册中启用公共客户端流并选择合适的账号类型。只勾选要同步的项目，按 Mac 显示的设备码在微软页面授权。无需应用密钥。组织策略可能禁止设备码登录。

PersonOS 运行时每 15 分钟同步一次。支持收件箱主题和发件人、未来两周日程、默认通讯录姓名、OneDrive 根目录文件名、OneNote 标题、默认待办列表、一个指定的 Teams 聊天以及分配给本人的 Planner 任务。每项有数量上限，见上表。只保存所列摘要，邮件正文和文件内容不在范围内。

停止采集会清除本机凭证并保留已保存的记录。更换范围请重新连接。可在 Microsoft 账号中撤销授权。
