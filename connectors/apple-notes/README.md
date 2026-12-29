# Apple Notes

Find recent ideas in **one private folder** without exporting notes. In PersonOS Hub install **Apple Notes**, choose **Connect** and enter the exact, unique folder name, for example `Orchard`. A full Notes folder ID starting with `x-coredata://` also works. A name follows whichever single folder has that name, even after replacement. Use an ID to pin a specific folder. Duplicate names, missing folders and shared folders cancel the run.

Allow [macOS Automation](https://support.apple.com/guide/mac-help/mchl07817563/mac) for Notes. macOS grants access to the app as a whole. The reader checks folder metadata to find your selection and verify its parent chain. It reads direct notes only, skipping shared and password-protected notes before requesting plain text. It can launch Notes. No token, private database access or Full Disk Access is needed.

Every 15 minutes while the Mac client runs, a scan checks up to 2,000 notes and takes the 50 most recently modified eligible notes. Use a smaller folder if checks time out or exceed the limit. Records contain the first line, up to 32 KiB of plain text and the modification time. Empty notes are skipped. Formatting and attachment files are omitted. Typed links and other personal details may remain. Folder and note IDs are hashed. Returning edits reuse their records. Older changes may be missed.

Review the [manifest](connector.json), [scope](local_scope.py), [worker](../../shared/macnotes/collect.py) and [publisher](../../shared/snapshots/publish.py). Python runs with your user permissions. A failed scan publishes nothing. Stop in **Installed** and revoke Automation in System Settings. Deleting, locking or moving a note or revoking access leaves past records in PersonOS.

## 中文指南

从**一个私人文件夹**持续采集最近的想法，无需导出。打开 PersonOS Hub，安装 **Apple Notes**，点「连接」，输入唯一且完整的文件夹名，例如 `读书札记`。也可填以 `x-coredata://` 开头的备忘录文件夹完整 ID。按名称连接会跟随当前唯一同名文件夹，重建同名文件夹后也会跟随。要固定文件夹请使用 ID。遇到重名、文件夹失效或共享时，本轮不写入。

允许通过 [macOS 自动化](https://support.apple.com/zh-cn/guide/mac-help/mchl07817563/mac)访问备忘录。系统按应用授权，插件通过文件夹信息确认目标和上级文件夹。只读取直属备忘录，读取纯文本前排除共享和受密码保护的条目。检查可能启动备忘录，无需令牌、私有数据库或完全磁盘访问权限。

Mac 客户端运行时每 15 分钟检查一次，文件夹最多 2,000 条，每次取最近修改的 50 条符合条件的备忘录。超限或超时请改用更小的文件夹。保存首行标题、最多 32 KiB 的纯文本和修改时间。跳过空白笔记，不保存富文本格式及附件文件，正文可能包含链接或私人信息。文件夹与备忘录 ID 会做哈希处理。再次读到修改时更新原记录，较早的变化可能遗漏。

安装前可检查[清单](connector.json)、[读取范围](local_scope.py)、[插件入口](../../shared/macnotes/collect.py)和[快照写入逻辑](../../shared/snapshots/publish.py)。Python 以当前用户权限运行，读取失败时整轮不写入。在「已安装」中停止，并可在系统设置中撤销自动化授权。删除、加锁、移走笔记或撤销授权后，已保存的记录仍会保留。
