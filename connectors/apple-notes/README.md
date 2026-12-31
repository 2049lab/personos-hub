# Apple Notes

Collect recent notes from **one private folder**.

1. Install **Apple Notes** from PersonOS Hub on your Mac. Choose **Connect**, then **Select**.
2. When macOS asks, allow [Automation](https://support.apple.com/guide/mac-help/mchl07817563/mac) access to Notes. Pick one private folder by name from the list. PersonOS keeps its ID for you.
3. Review the collection preview and allow collection.

macOS grants app-wide access. The reader verifies the folder and its parent folders are private. It reads only direct notes, skipping shared and password-protected notes before requesting plain text. It may launch Notes. No token, private database access or Full Disk Access is needed.

Every 15 minutes while the Mac client runs, a scan checks up to 2,000 notes and takes the 50 most recently modified eligible notes. Use a smaller folder if checks time out or exceed the limit. Records contain the first line, up to 32 KiB of plain text and the modification time. Empty notes are skipped. Formatting and attachment files are omitted. Typed links and other personal details may remain. Folder and note IDs are hashed. Returning edits reuse their records. Older changes may be missed.

Review the [manifest](connector.json), [scope](local_scope.py), [worker](../../shared/macnotes/collect.py) and [publisher](../../shared/snapshots/publish.py). Python runs with your user permissions. A failed scan publishes nothing. Stop in **Installed** and revoke Automation in System Settings. Deleting, locking or moving a note or revoking access leaves past records in PersonOS.

## 中文指南

从**一个私人文件夹**采集最近修改的备忘录。

1. 在 Mac 的 PersonOS Hub 安装 **Apple Notes**，点「连接」，再点「选择」。
2. 按系统提示允许通过 [macOS 自动化](https://support.apple.com/zh-cn/guide/mac-help/mchl07817563/mac)访问备忘录，然后在列表中按名称选择一个私人文件夹，无需手填 ID。
3. 核对采集范围，点「允许采集」。

系统按应用授权。插件会核实所选文件夹及其上级文件夹均未共享，只读取所选文件夹直属的备忘录，读取纯文本前排除共享和受密码保护的条目。检查可能启动备忘录，无需令牌、私有数据库或完全磁盘访问权限。

Mac 客户端运行时每 15 分钟检查一次，文件夹最多 2,000 条，每次取最近修改的 50 条符合条件的备忘录。超限或超时请改用更小的文件夹。保存首行标题、最多 32 KiB 的纯文本和修改时间。跳过空白笔记，不保存富文本格式及附件文件，正文可能包含链接或私人信息。文件夹与备忘录 ID 会做哈希处理。再次读到修改时更新原记录，较早的变化可能遗漏。

安装前可检查[清单](connector.json)、[读取范围](local_scope.py)、[插件入口](../../shared/macnotes/collect.py)和[快照写入逻辑](../../shared/snapshots/publish.py)。Python 以当前用户权限运行，读取失败时整轮不写入。在「已安装」中停止，并可在系统设置中撤销自动化授权。删除、加锁、移走笔记或撤销授权后，已保存的记录仍会保留。
