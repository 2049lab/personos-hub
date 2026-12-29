# Zotero Local

Keep the recent activity of **My Library** on this Mac in PersonOS. No API key, account login, export or running Zotero instance is needed.

1. In Zotero, open **Settings → Advanced → Files and Folders → Show Data Directory**. The default is `~/Zotero`.
2. In **Connectors → PersonOS Hub** on Mac build 22 or later, review the [entry point](collect.py), [database reader](directory_scope.py) and [manifest](connector.json). Install **Zotero Local** and choose **Connect**.
3. Select the folder directly containing `zotero.sqlite`. Selecting the file itself, the attachment folder, a parent folder or a symbolic link will fail. Keep the database available locally.

### What gets saved

Every minute while PersonOS runs, the worker checks the 150 most recently active supported items in the personal library. It includes titled books, chapters, conference papers, journal, magazine and newspaper articles, preprints, reports, theses, webpages, documents and manuscripts. Each record contains the title, type, up to eight authors, publication, date and DOI where available, plus the times added and modified.

The worker includes the most recent recorded attachment read time when available, the count of internal annotations, highlight and note counts and the most recent annotation change. The record timestamp is the latest of these events and the item's own dates. Changes and annotations do not imply a reading session. Zotero may have no read time for an item. The worker never estimates reading duration.

It excludes groups, feeds, trash, standalone notes, external annotations, attachment files and paths, highlighted passages, comments, abstracts, full text, URLs and tags. An item's title can itself be sensitive. The selected directory identity, library ID and item key keep updates together. The [Zotero cloud connector](../zotero/README.md) uses a separate identity. Connecting both can create duplicate records.

### Storage and limits

The worker runs with your local permissions. It reads a temporary binary image of the SQLite database into memory, queries only the listed metadata and writes only the resulting PersonOS snapshot. It keeps no database copy on disk, opens no attachment and makes no network requests. A private data directory can contain sensitive information beyond the columns queried.

The reader supports ordinary database files up to 128 MiB on Zotero schemas with annotation tables. It skips the entire run if the source changes, if a write journal is active or if a nonempty WAL file remains. Quit Zotero and retry in that case. Never delete database sidecars. Older changes outside the window may be missed. Stop collection in **Installed**. Existing copies remain after stopping or deleting an item upstream.

[Data directory](https://www.zotero.org/support/zotero_data) · [Database access](https://www.zotero.org/support/dev/client_coding/direct_sqlite_database_access) · [Zotero schema](https://github.com/zotero/zotero/blob/main/resource/schema/userdata.sql) · [Offline tests](../../tests/test_zotero_local.py)

## 中文指南

持续采集这台 Mac 上 Zotero「我的文库」的近期活动。无需 API 密钥、登录账号或导出文件，Zotero 退出后也能采集。

1. 在 Zotero「设置 → 高级 → 文件和文件夹」中点「显示数据目录」，默认位置是 `~/Zotero`。
2. 使用构建号 22 或更高的 Mac 客户端，在「连接器 → PersonOS Hub」查看[采集入口](collect.py)、[数据库读取逻辑](directory_scope.py)和[安装清单](connector.json)，安装 **Zotero Local** 后点「连接」。
3. 选择直接包含 `zotero.sqlite` 的本地目录。不能选择数据库文件本身、附件目录、上级目录或符号链接。请确保数据库已下载至本机。

### 采集范围

PersonOS 运行期间每分钟检查一次，在个人文库中选择最近有活动的 150 条支持类型的书目。支持图书、章节、会议论文、期刊与报刊文章、预印本、报告、学位论文、网页、文档和手稿。跳过无标题条目。每条保存标题、类型、最多八位作者、可用的出版物名称、出版日期、DOI、加入和修改时间。

如果 Zotero 记录了附件的最近阅读时间，会一并保存。另汇总内部批注总数、高亮数、便笺数和最近批注变更时间。以上活动和书目自身日期中的最晚时间用于排序。修改或批注不能证明当时在阅读，缺少阅读时间时留空，不推算阅读时长。

排除群组、订阅源、回收站、独立笔记、外部批注、附件文件及路径、高亮原文、评论、摘要、全文、网址和标签。标题本身仍可能含有隐私信息。按本机目录标识、文库 ID 和条目键去重。[Zotero 云端连接器](../zotero/README.md)使用另一套来源标识，同时开启可能产生重复记录。

### 存储与限制

插件以当前用户权限运行，在内存中临时载入 SQLite 数据库的二进制副本，只查询上述书目及活动字段，仅写出 PersonOS 采集结果。不会将数据库副本写入磁盘、打开附件或发起网络请求。数据目录内还可能有查询范围之外的隐私信息。

支持具有批注表、大小不超过 128 MiB 的普通数据库文件。若读取时源文件变化、存在未完成写入或 WAL 文件非空，本轮不写入，建议退出 Zotero 后重试。请勿自行删除数据库配套文件。超出窗口的旧变更可能遗漏。在「已安装」中停止采集，已保存的记录会保留，删除源条目也不会清除副本。

[数据目录说明](https://www.zotero.org/support/zotero_data) · [数据库访问说明](https://www.zotero.org/support/dev/client_coding/direct_sqlite_database_access) · [官方表结构](https://github.com/zotero/zotero/blob/main/resource/schema/userdata.sql) · [离线测试](../../tests/test_zotero_local.py)
