# WeCom · 企业微信

Read your own schedules and tasks through the [official WeCom CLI](https://github.com/WecomTeam/wecom-cli). The CLI holds the authorization. Mac runs the installed collector on a schedule.

1. Make the current `wecom-cli` available to the Mac app. Run these commands as the same macOS user.

   ```sh
   npm install -g @wecom/cli
   wecom-cli auth init
   wecom-cli identity whoami
   ```

2. Follow the official authorization flow. Your organization must allow identity, calendar and task reads. Check the [authorizing user's identity](https://github.com/WecomTeam/wecom-cli/blob/main/skills/wecomcli-shared/SKILL.md) and enter that person's case-sensitive `userid` beginning with `wo` in PersonOS. A bot ID, display name or token will not work.
3. Confirm the connection. The worker checks the active session before and after collection. A changed, missing or ambiguous user ID stops publication. If authorization expires, use the CLI to sign in again. Disable the collector to stop future reads.

### What is saved

- [Schedules](https://github.com/WecomTeam/wecom-cli/blob/main/skills/wecomcli-calendar/references/calendar-agenda.md) starting in the previous three days, today and the next seven days in China time. A non-shared calendar and your explicit attendee ID are required. Recurring instances are identified by schedule ID and start time.
- [Tasks](https://github.com/WecomTeam/wecom-cli/blob/main/skills/wecomcli-todo/references/todo-list.md) created during the last 14 calendar days including today. Includes ongoing and finished tasks you created or follow. Rejected, removed and hidden assignments are skipped. The timestamp uses the last update or creation time.
- Saves titles, times, task status and role, and hashed identifiers. Titles can contain sensitive text. The CLI may receive additional fields. The feed excludes participant fields, locations, descriptions and meeting links. Calendar and task reads must both succeed. The worker rejects incomplete pagination, more than five task pages of 20 or more than 2,000 records total. Empty results emit nothing. Existing imports are retained.

## 中文指南

在运行 PersonOS 的 Mac 用户下执行上面的三条命令，安装[企业微信官方 CLI](https://github.com/WecomTeam/wecom-cli) 并按提示授权。组织需允许读取身份、日程和待办。确保应用能找到 `wecom-cli`。在市场安装「企业微信」，把 `identity whoami` 返回的**授权人** `userid` 填入账号栏，保留大小写，通常以 `wo` 开头。这里仅接受此前缀的用户标识，不填机器人 ID、姓名或令牌。

每次采集前后核对授权人并逐条核对关联。按北京时间取前三天、今天和未来七天内开始、本人列在参与人中的非共享日程，周期日程按场次区分。取含今天在内近 14 个自然日创建的本人创建或参与的待办，包含进行中和已完成项，跳过已拒绝、移除或隐藏的参与关系。待办时间优先用更新时间，缺失时用创建时间。

保存标题、时间、待办状态和角色，以及经哈希处理的标识。标题可能含敏感内容。CLI 可能收到更多字段，采集器不另存参与人字段、地点、描述或入会链接。身份无法确认、切换账号、任一查询失败、待办超过五页（每页 20 条）或总记录超过 2,000 条时整批不写入。空结果不写入，历史记录保留。授权失效后请重新授权，停用采集器即可停止后续读取。
