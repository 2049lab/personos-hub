# VNote TODO

Follow tasks as you plan, reschedule or finish them in [VNote's native planner](https://github.com/vnotex/vnote-documentations/blob/main/docs/productivity/todo-planner.zh.md). The Mac collector reads saved files locally. No account, network access or recurring export is needed.

1. In VNote, create or open a personal TODO planner and save a task. Locate the folder directly containing the resulting `.todo` file. If syncing from another machine, make the files available offline first.
2. Review the [manifest](connector.json), [entry point](collect.py) and [reader](directory_scope.py). Install **VNote TODO** from PersonOS Hub, choose Connect and grant that folder. The Python worker runs with your user permissions.
3. Edit a due date or mark a task complete. The next scheduled check uses the saved task metadata. Choose a private folder. Files have no verifiable per-user ownership and all eligible planners in the folder are included.

## Saved records

- One row per open root task or root task completed within the last 30 days. The checkbox determines status. Open tasks use the creation instant, completed tasks use the completion instant. The original creation time, importance, due date and My Day are retained if present. Dates have no inferred time of day.
- A persisted task ID keeps edits, renames, reopening and moves to a sibling archive tied to the same record in that folder. The feed contains hashed folder and task identities. It omits paths, lists, tags, notes and nested steps. The task title itself may contain sensitive text.
- Uses VNote's [4.22.0 writer](https://github.com/vnotex/vnote/blob/v4.22.0/src/controllers/todoviewwindowcontroller.cpp) and [version 1 document format](https://github.com/vnotex/vnote/blob/v4.22.0/src/core/tododocument.cpp). Supports standard saved lists with `##` headings, list metadata and a root checkbox immediately followed by item metadata. Handwritten Markdown, legacy tasks missing an ID or the required timestamp, subfolders, hidden files, links and cloud placeholders are skipped.
- Limits per check are 10,000 directory entries, 64 candidate files, 2 MiB per file, 16 MiB combined and 2,000 eligible tasks. Conflicting rows, an unsupported document version, detected changes or exceeded limits abort publication. Empty results leave previous imports intact. Disable the connector to stop access. Removing tasks or the connector does not erase previous imports.

## 中文指南

在 VNote 的[原生 TODO 规划器](https://github.com/vnotex/vnote-documentations/blob/main/docs/productivity/todo-planner.zh.md)中创建并保存一条任务，找到**直接包含 `.todo` 文件的目录**。跨设备使用时先让文件同步到 Mac 本地。在 PersonOS Hub 安装 **VNote TODO**，点「连接」并选中该目录。无需令牌、联网或周期性导出。Python 以当前用户权限运行。采集器无法根据文件判定任务作者，请使用自己的专用目录。目录中所有符合条件的规划器都会被读取。

定时检查已保存的根任务，包含未完成项和近 30 天内完成的任务。按勾选状态判断是否完成。未完成任务的记录时间用创建时刻，已完成任务用完成时刻。保留标题、状态、创建时间，以及已有的重要标记、截止日期和「我的一天」。截止日只记录日期，不推算具体时刻。

同一目录内改名、改期、重开和移动至同级归档文件时，沿用持久任务 ID 更新原记录。目录和任务标识会做哈希处理。省略文件路径、列表、标签、备注和子步骤，任务标题本身可能包含敏感信息。

按 VNote 4.22.0 的版本 1 保存格式实现。支持带 `##` 标题和列表元数据的原生清单，任务勾选行后需紧跟任务元数据。跳过手写 Markdown、缺少持久 ID 或必要时间的旧任务、子目录、隐藏文件、链接和云端占位文件。

每轮最多检查一万个目录项、64 个候选文件、单文件 2 MiB、合计 16 MiB、有效任务 2,000 条。超限、版本不符、同一任务内容冲突或检测到文件正在变化时整批不写入。空结果保留历史记录。停用采集器可停止读取，删除原任务或移除采集器不会清空以往导入。
