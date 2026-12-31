# calibre

Find books you added to your personal library and see where the desktop viewer last saved your position. A title can appear with only its catalogue date. The collector never treats that date as reading activity.

## Connect a library

1. In **Connectors → PersonOS Hub** on Mac build 22 or later, review the [reader](directory_scope.py), [publisher](collect.py) and [manifest](connector.json). Install **calibre** and choose **Connect**.
2. Select the root of your own calibre library, the folder containing `metadata.db`. Keep it available locally. Selecting the parent of several libraries, a book folder or a database file will not work.
3. Confirm the folder. No password, cloud account or running calibre process is needed. Use a private library. A shared library can contain activity from other people.

## What you can find

PersonOS checks the selected library about once a minute while running. Each run updates one record per book for up to 200 titles with the newest library dates, saved desktop positions or annotation updates. An old book can reappear after a new highlight. Times are converted to UTC.

- Each record includes the title, up to eight authors, up to 16 tags and the [catalogue date](https://github.com/kovidgoyal/calibre/blob/master/src/calibre/db/cache.py) when available. That date can be edited in calibre.
- The latest [desktop viewer position](https://github.com/kovidgoyal/calibre/blob/master/src/calibre/gui2/viewer/integration.py) includes its save time, format and percentage. Only calibre's [local desktop identifier](https://github.com/kovidgoyal/calibre/blob/master/src/calibre/db/constants.py) qualifies. A position can change when you skip ahead. It cannot establish time spent or completion.
- For the [local viewer](https://github.com/kovidgoyal/calibre/blob/master/src/calibre/db/backend.py), the worker counts surviving highlights and bookmarks across formats and includes their most recent update. Imported or synchronized annotations can be present. Web user rows and deleted entries are excluded. Older libraries without activity tables can still supply catalogue records.

The timeline uses the latest of these known dates. A record with no usable date is skipped. The library UUID and book identifiers are hashed, so moving the library preserves identity. Deletions and changes outside the window may leave older saved records. Stop future collection in **Installed**.

## Local access

The Python worker runs with your Mac user permissions. It uses only a read-only copy of [metadata.db](https://github.com/kovidgoyal/calibre/blob/master/resources/metadata_sqlite.sql) in memory. SQLite checks the annotation deletion flag without returning any annotation text to the worker. Saved records exclude passages, note bodies, bookmark names, exact page locators, filenames and paths. The worker does not open e-books, covers or attachments and makes no network requests. Titles, authors and tags can still reveal private interests.

The database must be a regular file of at most 128 MiB. The reader rejects links, changing files and nonempty database journals. If the library is busy, close calibre and let PersonOS retry. Keep all database files intact.

## 中文指南

可查询私人书库中新加入的书、桌面阅读器上次保存的位置，以及哪些书有高亮和书签。仅有入库时间的书不会被标成读过。

1. 在 Mac 版 PersonOS 构建 22 或更高版本的「连接器 → PersonOS Hub」中，检查[读取代码](directory_scope.py)、[写入代码](collect.py)和[安装清单](connector.json)，安装 **calibre** 后点「连接」。
2. 选择本人书库中直接包含 `metadata.db` 的根目录。请保持目录在本机可用。不要选择多个书库的上级目录、单本书的文件夹或数据库文件。
3. 确认目录即可，无需密码、云账号或启动 calibre。请使用私人书库，共用书库可能包含其他人的活动。

PersonOS 运行期间约每分钟检查一次所选书库。每次最多更新 200 本书，按入库日期、最近保存位置时间、最近批注更新时间中的最新值排序，每本书一条记录。给旧书新增高亮也能让它再次进入同步范围。时间统一转换为 UTC。没有有效日期的记录会跳过。

- 书名、最多 8 位作者、16 个标签和可用的入库日期。calibre 允许编辑这个日期。
- 仅在有[桌面阅读器记录](https://github.com/kovidgoyal/calibre/blob/master/src/calibre/gui2/viewer/integration.py)时，补充最近保存位置的时间、格式和百分比。跳页也会改变位置，无法据此判断阅读时长或是否读完。
- 按书汇总[本地阅读器](https://github.com/kovidgoyal/calibre/blob/master/src/calibre/db/backend.py)各格式中仍有效的高亮和书签数量，附最近更新时间。排除网页用户和已删除的条目。本地记录可能含导入或同步而来的批注。缺少活动表的旧版书库仍可采集书目。

插件以当前 Mac 用户权限运行，只把[书库元数据库](https://github.com/kovidgoyal/calibre/blob/master/resources/metadata_sqlite.sql)读入内存。SQLite 检查批注的删除标志，不向采集代码返回正文。插件不打开电子书、封面或附件，不联网，不保存摘录、笔记正文、书签名称、精确页内定位符或文件路径。书名、作者和标签仍可能透露个人兴趣。

数据库上限 128 MiB。遇到链接、文件变动或非空数据库日志时本轮不写入。若书库正忙，请关闭 calibre 等待下次同步，保留所有数据库文件。书库和书籍标识均以哈希值保存，移动书库仍沿用原有记录。同步范围外的变更和已删除的书可能保留旧记录。可在「已安装」停止采集。
