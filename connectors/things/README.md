# Things

Track what you planned and completed in **one Things 3 project**. In Things for Mac, select the project and copy its link. Install **Things** in PersonOS Hub, choose **Connect**, then paste the project link (`things:///show?id=…`) or its bare project ID. A to-do, list or area link will not work.

Allow [macOS Automation](https://support.apple.com/guide/mac-help/mchl07817563/mac) for Things. The system grants app-wide access. The reader uses the [Things scripting interface](https://culturedcode.com/things/support/articles/4562654/) to read only tasks belonging to the selected project. It may launch Things. No API token or cloud credentials are required.

Every 15 minutes while the Mac client runs, the reader checks up to 2,000 project tasks and saves up to 100 recently modified tasks returned by Things. Choose a smaller project if scans exceed the limit or time out. Records include title, status, modification time and available due and completion dates. Task notes, tags and contacts are excluded. Titles may include sensitive details. Project and task IDs are hashed. Repeated edits update the same record. Older or logged tasks can fall outside the returned set.

Review the [manifest](connector.json), [scope](local_scope.py), [worker](../../shared/macnotes/collect.py) and [publisher](../../shared/snapshots/publish.py). Python runs with your user permissions. Lost access, an invalid project or a failed check publishes nothing. Stop in **Installed** and revoke Automation in System Settings. Existing records remain after deletion, moves or disconnection.

## 中文指南

持续查看 **Things 3 单个项目**中计划和完成的待办。在 Mac 版 Things 选中项目，复制项目链接。在 PersonOS Hub 安装 **Things**，点「连接」，粘贴项目链接（`things:///show?id=…`）或单独的项目 ID。待办、清单和领域的链接不可用。

允许通过 [macOS 自动化](https://support.apple.com/zh-cn/guide/mac-help/mchl07817563/mac)访问 Things。系统按应用授权，插件通过 [Things 脚本接口](https://culturedcode.com/things/support/articles/4562654/)只读取所选项目中的任务。检查可能启动 Things，无需 API 令牌或云端账号凭据。

Mac 客户端运行时每 15 分钟检查一次，项目最多 2,000 条任务，每次保存 Things 返回的最近修改的 100 条。超限或超时请换用更小的项目。保存标题、状态、修改时间及可用的截止日期和完成时间。不读取任务备注、标签或联系人。标题本身可能含私人信息。项目与任务 ID 会做哈希处理，重复采集时更新原记录。较早或已记入日志的任务可能不在返回范围内。

安装前可检查[清单](connector.json)、[读取范围](local_scope.py)、[插件入口](../../shared/macnotes/collect.py)和[快照写入逻辑](../../shared/snapshots/publish.py)。Python 以当前用户权限运行。访问失效、项目无效或检查失败时整轮不写入。在「已安装」中停止，也可在系统设置撤销自动化授权。删除或移动待办、停止连接后，已保存的记录仍会保留。
