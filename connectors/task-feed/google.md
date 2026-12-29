[Scheduled task feed](README.md) · [Exporter](../../shared/snapshots/google.py) · [Offline tests](../../shared/snapshots/test_google.py) · [中文指南](#中文指南)

# Google Workspace scheduled export

Use a signed-in [Google Workspace CLI](https://github.com/googleworkspace/cli) and Python 3.11 on macOS. This optional script runs once per invocation. PersonOS reads the resulting files. It never launches `gws`, receives its credentials or calls a model for this task.

| Grant | Window | Saved data | Google read scopes |
| --- | --- | --- | --- |
| `gmail` | First page(s) of the current inbox | Subject, From header and receipt time. No message body, preview or attachment. | [gmail.metadata](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/get) |
| `calendar` | Ongoing and upcoming primary calendar events over 14 days, ordered by start | Title and start time. All-day events use midnight in the calendar time zone. | [calendar.calendarlist.readonly](https://developers.google.com/workspace/calendar/api/v3/reference/calendarList/get) and [calendar.events.readonly](https://developers.google.com/workspace/calendar/api/v3/reference/events/list) |

## Set up a job

Sign in to the CLI yourself and verify the active account. Keep the CLI configuration outside the export folder. From this directory, replace the example email with your own primary address. Grant and run only the service you want.

```sh
folder="$HOME/Documents/PersonOS-Google"
python3 -IB google.py grant gmail "$folder" --account you@example.invalid
python3 -IB google.py run gmail "$folder" --limit 30
```

To include the calendar, grant it separately.

```sh
python3 -IB google.py grant calendar "$folder" --account you@example.invalid
python3 -IB google.py run calendar "$folder"
```

Inspect the output locally. In PersonOS install **Scheduled task feed** and select this dedicated directory. Point an existing scheduler at the corresponding `run` command, using absolute paths to Python, the script and the folder. Give the job the same user, trusted `PATH` and CLI configuration. For a command-only Agent job, disable model processing and keep the output local. Schedule only `run`. The script does not install a scheduler.

## Limits and withdrawal

- Each run replaces `gmail.posfeed` or `calendar.posfeed` atomically. The default window is 50 candidates. Set `--limit` to 1–2,000. A run follows up to 50 pages, performs one metadata request per inbox candidate and accepts files up to 8 MiB. A limit warning means additional results were available. Busy accounts can miss changes between runs. Long labels are shortened to fit the feed.
- The exporter checks the [Gmail identity](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users/getProfile) or primary calendar before and after the read. It binds requests to the verified address. Each folder keeps a local account digest and separate grant markers. Use a new folder for a different account. Account and item identifiers are hashed. Titles and sender headers are readable and may contain personal information. Only use a private directory.
- A failed request, invalid page, unexpected account or revoked grant leaves the previous feed untouched. The job returns a nonzero exit code. A valid empty window replaces the feed with an empty array. Removing rows does not remove records already imported into PersonOS.
- Disable the corresponding scheduled job and revoke the local grant. A run already in progress checks the grant again before publishing. To stop ingestion, disconnect the folder in PersonOS. Manage Google authorization separately in your Google account.

```sh
python3 -IB google.py revoke gmail "$folder"
python3 -IB google.py revoke calendar "$folder"
```

The [tests](../../shared/snapshots/test_google.py) use simulated CLI responses. Run `python3 -IB test_google.py` without a Google account.

## 中文指南

独立脚本请在 `shared/snapshots/` 目录运行。

先自行登录 [Google Workspace CLI](https://github.com/googleworkspace/cli)。按上方命令把示例邮箱换成主账号地址。只授权需要的服务，Gmail 和主日历分别执行一次 `grant`，然后用 `run` 检查输出。每个账号使用独立的私人目录。首次授权会核验当前账号。只把 `run` 交给现有定时器或 Agent 的命令任务，使用绝对路径并关闭模型处理。在 PersonOS「定时任务」里选择输出目录。

Gmail 只取收件箱邮件主题、发件人和收件时间。主日历只取正在进行和未来 14 天日程的标题与开始时间。每次默认检查 50 条，最多 2,000 条。频繁更新的账号可能漏掉两轮之间的内容。导出文件里仍可能有个人信息。

出错、账号切换或授权失效时保留上次成功的文件。停止采集时，分别停掉外部定时任务、执行上方对应的 `revoke` 命令、在 PersonOS 断开目录。已有导出文件和已导入资料都会保留。Google 本身的访问权限在 Google 账号中管理。
