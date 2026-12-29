# Logseq

Bring journal entries, linked notes and visible task states from a local [Logseq file graph](https://github.com/logseq/og) into PersonOS. The worker reads files directly. Logseq can be closed. No API key, network service or export is required.

## Connect a graph

1. In **Connectors → PersonOS Hub** on Mac build 22 or later, review the [entry point](collect.py), [reader](directory_scope.py) and [manifest](connector.json). Install **Logseq**, then choose **Connect**. Python runs with your Mac user permissions.
2. Select the **graph root**, the folder containing a real `logseq/` directory and at least one of `journals/` or `pages/`. Use a graph you are comfortable sharing with PersonOS. The reader looks only at direct `.md` and `.org` files in those two default folders. It never opens graph settings, follows note links or fetches attachments. Custom folders and [DB graphs](https://github.com/logseq/docs/blob/master/db-version-changes.md) are unsupported.

## What is saved

- Each eligible entry keeps its title and full UTF-8 text, including tags, links and properties. A short count of [task markers](https://github.com/logseq/docs/blob/master/pages/Tasks.md) and checkboxes precedes the text when found. These counts describe the current file, not a history of status changes.
- Journal filenames such as `2026_05_03.md`, `2026-05-03.org` and `20260503.md` use that date at Mac local midnight. Pages and other journal names use the file modification time.
- A stable ID combines the local graph identity and the relative file path. Editing the file updates its entry. Renaming a note or moving to another graph may create a separate entry.

**Privacy.** The reader skips entire files marked with common signals such as `private:: true`, `public:: false`, `visibility:: private`, `#private` or `:noexport:`. It also skips private filename prefixes such as `private___`. These checks are conservative and can miss custom markers. Unmarked notes, including nonpublic notes, are in scope. Inspect your graph before connecting.

While running, PersonOS checks about once a minute. It considers the 100 most recently modified candidate files up to 256 KiB each, with an 8 MiB batch limit. Files outside these limits may be missed. Hidden files, links, cloud placeholders, binary files and attachments are skipped. A linked graph directory, an inconsistent read or more than 100,000 directory entries aborts the batch. Stop in **Installed** to end access. Removing a note or adding a privacy marker does not erase previously saved copies.

## 中文指南

从本地 [Logseq 文件图谱](https://github.com/logseq/og)同步日记、页面和任务状态。无需启动 Logseq、申请令牌、联网或手动导出。

1. 在 Mac 客户端构建 22 或更新版本的「连接器 → PersonOS Hub」查看[采集入口](collect.py)、[读取逻辑](directory_scope.py)和[安装清单](connector.json)，安装 **Logseq** 后点击「连接」。Python 以当前 Mac 用户权限运行。
2. 选择**图谱根目录**。它需要包含真实的 `logseq/` 目录，且至少存在 `journals/` 或 `pages/` 中的一个。只检查这两个默认目录直接包含的 `.md` 和 `.org` 文件。跳过图谱设置、子目录和附件，不展开双链。暂不支持自定义目录和[数据库图谱](https://github.com/logseq/docs/blob/master/db-version-changes.md)。

每条记录保留标题和 UTF-8 全文，包括标签、链接和属性。识别到[任务标记](https://github.com/logseq/docs/blob/master/pages/Tasks.md)或复选框时，会在正文前汇总当前状态，不回溯状态变更历史。以 `2026_05_03`、`2026-05-03` 或 `20260503` 命名的日记按当天本地零点标记，其余日记及页面使用文件修改时间。按本机图谱标识与相对路径去重，原地编辑更新同一条记录，重命名或更换图谱可能新增记录。

**授权前请确认范围。** 检测到 `private:: true`、`public:: false`、`visibility:: private`、`#private`、`:noexport:` 等标记，或文件名以 `private___` 等私密前缀开头，会跳过整篇。自定义标记可能无法识别，未标记的非公开笔记也在读取范围内。

PersonOS 运行期间约每分钟检查一次，取最近修改的 100 个候选文件，单个不超过 256 KiB，每批最多 8 MiB。超过这些限制的内容可能遗漏。跳过隐藏文件、链接、云端占位文件、二进制文件和附件。图谱目录为符号链接、读取时文件发生变化或目录项超过 10 万个时，整批不写入。在「已安装」中停止即可结束访问。删除笔记或后来补加私密标记不会清除此前保存的副本。
