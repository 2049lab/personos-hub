# DingTalk · 钉钉

Read your primary calendar and the tasks you execute through the [official DingTalk Workspace CLI](https://github.com/DingTalk-Real-AI/dingtalk-workspace-cli). Mac runs the installed collector on a schedule. The session stays with the CLI.

1. Install the official CLI and make `dws` available to the Mac app. Run these commands as the same macOS user.

   ```sh
   DWS_NO_SKILLS=1 npm install -g dingtalk-workspace-cli
   dws auth login
   dws profile list --format json
   ```

2. Allow calendar and task reads. An administrator may need to enable CLI access for your organization. In PersonOS, install DingTalk and enter the exact case-sensitive `profile` value (`corpId:userId`). Skip name aliases and temporary tokens.
3. Confirm the connection. The worker checks both IDs before and after collection and pins every command to the selected profile. If the CLI can no longer renew the session, sign in again. Disable the connector to stop future reads. Removing a CLI session also affects other clients using it.

### What is saved

- [Calendar](https://github.com/DingTalk-Real-AI/dingtalk-workspace-cli/blob/main/skills/multi/dingtalk-calendar/scripts/calendar_today_agenda.py) includes events starting in the previous three days, today and the next seven days in China time. Only owner-access primary calendars qualify. Canceled and declined events are skipped. Up to three calendars and three pages of 100 events each.
- [Tasks](https://github.com/DingTalk-Real-AI/dingtalk-workspace-cli/blob/main/skills/multi/dingtalk-todo/scripts/todo_daily_summary.py) include open and completed executor tasks due within that window. Each state is limited to five pages of 20. The timestamp is the due date. Undated tasks are skipped.
- Saves titles, times, task status and hashed identifiers. Titles can contain sensitive text. Descriptions, locations, participant fields and attachments stay out of the feed. Reads can return more fields to the CLI before filtering. Both reads must finish. Failed authentication, an unavailable primary calendar or incomplete pagination prevents publication. An empty result emits nothing. Existing imports are retained.

## 中文指南

在 Mac 上安装[钉钉官方 CLI](https://github.com/DingTalk-Real-AI/dingtalk-workspace-cli)，用运行 PersonOS 的同一用户执行上面的三条命令，完成登录并允许读取日程和待办。组织未启用 CLI 时需要管理员放行。确认 Mac 应用能找到 `dws`，在市场安装「钉钉」，把返回的 `profile` 原样填入账号栏，格式为 `corpId:userId`，区分大小写。无需填写令牌。

每次定时采集都会在开始和结束时校验组织及用户。按北京时间取前三天、今天和未来七天内开始的本人主日历日程，以及同一时段到期的本人执行的待办，包含已完成项。日程以开始时间记录，待办以截止时间记录。跳过共享日历、已取消或已拒绝的日程和无截止日期的待办。

最多读取三个本人主日历，每本三页、每页 100 条。每种待办状态最多五页、每页 20 条。仅保留标题、时间、待办状态和经哈希处理的标识。标题可能含敏感信息。CLI 可能收到完整响应，采集器不会另存描述、地点、参与人字段或附件。任一权限失效、无可核验主日历或翻页未完成，整批不写入。空结果不写入，历史记录保留。登录到期且无法自动续期时请重新登录。停用采集器即可停止后续读取。
