# KOReader

See which books you read, for how long and across how many distinct pages. PersonOS reads the local database created by KOReader’s [Reading statistics plugin](https://github.com/koreader/koreader/blob/master/plugins/statistics.koplugin/main.lua). No account, API key, manual exports or book files are needed.

## Connect

1. Enable reading statistics in KOReader and let it record a reading session. Close the book to save pending activity. Locate the **settings folder containing `statistics.sqlite3`**. Use a personal profile. The database cannot distinguish different people using one reader.
2. Make that folder available on your Mac. For another device, an existing [one-way Syncthing mirror](https://docs.syncthing.net/users/foldertypes.html) of settled statistics can keep the Mac copy current. Keep unrelated settings out of the mirror. Sync after KOReader finishes writing. Copying an active SQLite database may leave it stale or inconsistent. PersonOS does not configure device sync or connect to a reader remotely.
3. In **Connectors → PersonOS Hub** on Mac build 22 or later, review the [entry point](collect.py), [reader](directory_scope.py) and [manifest](connector.json). Install **KOReader**, choose **Connect** and select the specific folder containing the file. The worker runs with your Mac user permissions.

## How reading is counted

- One record per book and Mac local date over the last 30 days, including today. Each record contains the title, date, seconds read, distinct pages and the first recorded reading time for that day. Recorded page time is a reading estimate. It cannot establish attention or comprehension.
- The worker reads raw `page_stat_data` visits and the book ID, title and current page count from `book`. Visits crossing midnight are split. Overlapping intervals within each book count once. Page ranges are rescaled to the current book layout using KOReader’s formula, then counted once per day. Rereading adds time without recounting the same page. Totals may differ from KOReader’s own display after layout changes, clock changes or overlapping sessions.
- IDs use the selected folder’s identity, book ID and date. A new copy of the same database in the same folder updates existing records. Use separate folders for unrelated databases. No book contents, notes, authors, highlights, file paths or device settings are saved.

## Freshness and limits

PersonOS checks about once a minute while running. Only saved and synced activity can appear. It reads a private in-memory snapshot and leaves the database untouched. Symlinks, hard links, cloud placeholders, a changing file, a nonempty WAL or rollback journal, or an unsupported schema prevent publication. Let KOReader finish saving and syncing before the next check. Older databases with only `page_stat` need a KOReader upgrade.

The worker accepts databases up to 128 MiB and checks at most 100,000 candidate visits. Larger inputs fail without partial results. Up to 2,000 daily book records are saved, newest days first. Requires Python 3.11+ with SQLite deserialization. Stop access in **Installed**. Removing the source does not erase saved summaries.

## 中文指南

按书和日期回看阅读时长与去重页数。直接读取 KOReader [阅读统计插件](https://github.com/koreader/koreader/blob/master/plugins/statistics.koplugin/main.lua)生成的本地数据库，不需要令牌、手工导出或电子书文件。

1. 在 KOReader 启用阅读统计，阅读后关闭书籍，让未保存的记录写入数据库。找到**直接包含 `statistics.sqlite3` 的设置目录**。请使用个人阅读记录，共用一个数据库时无法分辨不同读者。
2. 让 Mac 能访问该目录。如果阅读器在另一台设备上，可用 [Syncthing 单向同步](https://docs.syncthing.net/users/foldertypes.html)等方式让已写完的统计副本保持更新。避免同步无关设置。复制正在写入的 SQLite 文件可能导致数据滞后或不一致。PersonOS 不会代为设置设备同步或远程连接阅读器。
3. 在 Mac 客户端构建 22 或更新版本的「连接器 → PersonOS Hub」查看[采集入口](collect.py)、[读取代码](directory_scope.py)和[安装清单](connector.json)。安装 **KOReader** 后点「连接」，选择上述具体目录。Python 以当前用户权限运行。

按 Mac 本地日历读取含今天在内的最近 30 天，每本书每天一条。记录书名、日期、阅读秒数、去重页数和当天首次阅读时间。阅读时长来自页面停留记录，只能估算阅读活动。跳过书籍内容、笔记、作者、划线、文件路径及设备设置。

使用原始阅读时段表 `page_stat_data`，并从 `book` 取得书籍编号、标题和当前页数。跨午夜按天拆分。同一本书内重叠的秒数只计一次，页码按 KOReader 的排版换算规则映射后去重。重读同一页只增加时长。排版变化、设备时钟差异或时段重叠时，结果可能和阅读器界面略有不同。

按所选目录标识、书籍编号及日期去重。同一目录内更新数据库副本会更新原记录。不同阅读库请使用不同目录。PersonOS 运行时约每分钟检查一次，仅能看到已落盘且已同步的记录。只在内存中读取数据库快照，不修改源文件。遇到链接、云端占位文件、数据库正在变化、非空 WAL 或回滚日志、表结构不兼容时，本轮不写入。请让阅读器完成保存及同步，等待下轮检查。仅有旧版 `page_stat` 表的数据库需先通过 KOReader 升级。

数据库上限 128 MiB，候选阅读时段最多 10 万条，超出时整批不写入。每轮最多保留 2,000 条每日每书记录，日期较新的优先。需要支持 SQLite 内存反序列化的 Python 3.11 或更新版本。在「已安装」停止即可结束访问。删除来源不会清除已保存的摘要。
