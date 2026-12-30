# Feishu

Find what was on your primary calendar, what you still owe and when you finished a task. PersonOS uses your existing [official Feishu CLI login](https://github.com/larksuite/cli/blob/v1.0.102/README.zh.md) on this Mac. Each pass verifies the current `open_id` before reading and again before publishing.

## Connect

1. Install Node.js and make sure the Mac app can find both Node and `lark-cli`. Run the following in Terminal. Select the Feishu app for your own account during setup.

   ```sh
   npx @larksuite/cli@latest install
   lark-cli config init
   lark-cli auth login --scope "calendar:calendar.event:read task:task:read"
   lark-cli api GET /open-apis/authen/v1/user_info --as user
   ```

2. Approve calendar event and task reads. An organization may require approval. To keep the session renewable, enable **Refresh user_access_token** on a custom app, publish the change and log in again. The CLI requests `offline_access` automatically. [That scope alone cannot enable renewal.](https://github.com/larksuite/cli/blob/v1.0.102/cmd/auth/login_messages.go)
3. In **Connectors → PersonOS Hub**, review the [reader](session_scope.py), [worker](../../shared/cnwork/cnwork.py) and [manifest](connector.json). Install **Feishu** and choose **Connect**. Copy only `data.open_id` from the final command, including `ou_`. Keep the rest of the profile private. PersonOS needs no token or app secret.

## What is kept

- [Primary calendar](https://github.com/larksuite/cli/blob/v1.0.102/shortcuts/calendar/calendar_agenda.go) events overlapping the previous and next seven days. Each record includes the title, start and end. Cancelled, declined and untitled events are skipped. All-day ranges exclude the end date. They use the event's time zone when supplied and the Mac's local time zone otherwise. A window over the service limit of 1,000 instances can fail.
- [My tasks](https://github.com/larksuite/cli/blob/v1.0.102/shortcuts/task/task_get_my_tasks.go) up to the first 100 open and 100 completed results per pass. Only tasks explicitly assigning you are saved, including joint assignments. Each carries its title, state, creation time for open tasks or completion time for finished tasks, and any due date. All-day deadlines use the Mac's time zone. A completed task updates the same record.
- Every request uses the user identity. The worker saves hashed identifiers and excludes profile fields, descriptions, meeting links, guest lists, other assignees and attachments. Titles may still contain sensitive text. No messages or documents are queried.

The Python worker runs with your Mac user permissions every 15 minutes while the app is running. Missing access, an account mismatch or a failed query aborts publication. Sign in again if renewal expires. Edits outside these windows and deleted items can leave older records in place. Stop collection in **Installed**. Use `lark-cli auth logout` to remove the shared local login. Saved records remain.

## 中文指南

可查询自己主日历上的安排、还有什么任务要做、哪些任务何时完成。插件使用这台 Mac 上的[飞书官方 CLI](https://github.com/larksuite/cli/blob/v1.0.102/README.zh.md)，读取前和写入前都核对当前用户的 `open_id`。

1. 安装 Node.js，确保 Mac 应用能找到 Node 和 `lark-cli`。在终端逐行运行上方四条命令。初始化时选择本人账号所在的飞书应用。
2. 授予日程和任务只读权限，所在组织可能需要审批。使用自建应用时，开启「刷新 user_access_token」并发布新版本，再登录一次。CLI 自动请求 `offline_access`，[仅申请该权限无法保证续期](https://github.com/larksuite/cli/blob/v1.0.102/cmd/auth/login_messages.go)。
3. 在「连接器 → PersonOS Hub」检查[读取代码](session_scope.py)、[运行代码](../../shared/cnwork/cnwork.py)和[安装清单](connector.json)，安装 **飞书** 后点「连接」。最后一条命令会显示个人资料，只复制 `data.open_id` 的值，保留 `ou_` 前缀。无需填写令牌或应用密钥。

[主日历](https://github.com/larksuite/cli/blob/v1.0.102/shortcuts/calendar/calendar_agenda.go)读取过去和未来各七天内的日程，保存标题和起止时间。跳过已取消、已拒绝和无标题项。全天日程不含结束日，优先使用日程标明的时区，缺少时区时按 Mac 所在时区处理。窗口内超过 1,000 个日程实例时，服务可能拒绝查询。

[我的任务](https://github.com/larksuite/cli/blob/v1.0.102/shortcuts/task/task_get_my_tasks.go)每次最多取未完成、已完成各前 100 条，只保存明确指派给本人的任务，含共同负责的任务。记录标题、状态、截止日期，以及待办的创建时间或已完成任务的完成时间。全天截止日期按 Mac 所在时区处理。完成任务后原记录会更新。

所有请求均使用本人身份。账号和记录标识以哈希值保存，不保存个人资料、描述、会议链接、来宾名单、其他执行人或附件。标题本身可能含敏感信息。插件不查询聊天和文档。

Mac 应用运行时，Python 插件以当前用户权限每 15 分钟检查一次。权限不足、账号变化或查询失败时本轮不写入。续期失效后需重新登录。窗口外的变更和删除可能无法同步。可在「已安装」停止采集，执行 `lark-cli auth logout` 可移除本机共用的 CLI 登录，已保存的记录仍会保留。
