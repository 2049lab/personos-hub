# Things

Track planned and completed tasks in **one project**. Requires Things 3 for Mac.

1. Install **Things** from PersonOS Hub on your Mac. Click **Choose a Things Project**.
2. When macOS asks, allow [Automation](https://support.apple.com/guide/mac-help/mchl07817563/mac) access to Things. Pick one project by name from the list. PersonOS keeps the project ID for you.
3. Review the collection preview and allow collection.

macOS grants app-wide access. The reader uses the [Things scripting interface](https://culturedcode.com/things/support/articles/4562654/) to read tasks only from the selected project. It may launch Things. No API token or cloud credentials are required.

Every 15 minutes while the Mac client runs, the reader checks up to 2,000 project tasks and saves up to 100 recently modified tasks returned by Things. Choose a smaller project if scans exceed the limit or time out. Records include title, status, modification time and available due and completion dates. Task notes, tags and contacts are excluded. Titles may include sensitive details. Project and task IDs are hashed. Repeated edits update the same record. Older or logged tasks can fall outside the returned set.

Review the [manifest](connector.json), [scope](local_scope.py), [worker](../../shared/macnotes/collect.py) and [publisher](../../shared/snapshots/publish.py). Python runs with your user permissions. Lost access, an invalid project or a failed check publishes nothing. Stop in **Installed** and revoke Automation in System Settings. Existing records remain after deletion, moves or disconnection.

## 中文指南

查看 **Things** 单个项目中的计划和完成情况。需要 Mac 版 Things 3。

1. 在 Mac 的 PersonOS Hub 安装 **Things**，点「选择 Things 项目」。
2. 按系统提示允许通过 [macOS 自动化](https://support.apple.com/zh-cn/guide/mac-help/mchl07817563/mac)访问 Things，然后在列表中按名称选择一个项目。无需复制项目链接或手填 ID。
3. 核对采集范围，点「允许采集」。

系统按应用授权，插件通过 [Things 脚本接口](https://culturedcode.com/things/support/articles/4562654/)只读取所选项目中的任务。检查可能启动 Things，无需 API 令牌或云端账号凭据。

Mac 客户端运行时每 15 分钟检查一次，项目最多 2,000 条任务，每次保存 Things 返回的最近修改的 100 条。超限或超时请换用更小的项目。保存标题、状态、修改时间及可用的截止日期和完成时间。不读取任务备注、标签或联系人。标题本身可能含私人信息。项目与任务 ID 会做哈希处理，重复采集时更新原记录。较早或已记入日志的任务可能不在返回范围内。

安装前可检查[清单](connector.json)、[读取范围](local_scope.py)、[插件入口](../../shared/macnotes/collect.py)和[快照写入逻辑](../../shared/snapshots/publish.py)。Python 以当前用户权限运行。访问失效、项目无效或检查失败时整轮不写入。在「已安装」中停止，也可在系统设置撤销自动化授权。删除或移动待办、停止连接后，已保存的记录仍会保留。
