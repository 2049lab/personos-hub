# Bear

Follow new and edited Bear notes with **one exact tag**. Install [Bear 2.8 or later](https://bear.app/faq/command-line-interface/) at `/Applications/Bear.app`. In PersonOS Hub install **Bear**, choose **Connect** and enter a simple tag such as `#garden` or `garden/seeds`. Use letters, digits, underscores and internal hyphens. No spaces, numeric-only tags, wildcards or custom search expressions. No AI client or token is required.

The worker only runs the bundled `bearcli search` command. The CLI itself has broader read and write access. [Exact-tag search](https://bear.app/faq/how-to-search-notes-in-bear/) excludes subtags and locked notes. The reader verifies tags in the response and skips flagged encrypted, shared, archived or trashed notes. Search runs against the local library. Bear sync and account identity are outside the worker's control. Disconnect before changing libraries. Reusing the same tag will also select new matches.

Every 15 minutes while the Mac client runs, the worker checks up to 30 search results and saves title, up to 32 KiB of Markdown and modification time. Markdown can include private links, inline tags or attachment references. Attachment files are never fetched. The tag scope and note ID are hashed for identity. Edits reuse records. A busy tag can hide older changes. Use a dedicated tag to narrow the scope.

Review the [manifest](connector.json), [scope](local_scope.py), [worker](../../shared/macnotes/collect.py) and [publisher](../../shared/snapshots/publish.py). Python runs with your user permissions. A failed command or unsupported response publishes nothing. Stop in **Installed**. Removing a tag, locking a note or stopping collection leaves saved records in place.

## 中文指南

用**一个精确标签**持续采集 Bear 的新增和修改。在 `/Applications/Bear.app` 安装 [Bear 2.8 或更高版本](https://bear.app/faq/command-line-interface/)。在 PersonOS Hub 安装 **Bear**，点「连接」，输入 `#花园` 或 `花园/种子` 等单个标签。支持文字、数字、下划线和中间的短横线，不支持空格、纯数字标签、通配符和自定义搜索表达式。无需 AI 客户端或令牌。

插件只调用 Bear 自带的 `bearcli search`，该工具本身有较广的读写权限。使用[精确标签搜索](https://bear.app/faq/how-to-search-notes-in-bear/)排除子标签和锁定笔记，插件再次核对返回的标签，跳过有加密、共享、归档或废纸篓标记的条目。搜索范围为本机资料库，插件无法核验云端同步和账号身份。切换资料库前请先断开连接。重复使用同一标签会让新的匹配笔记也被采集。

Mac 客户端运行时每 15 分钟检查一次，每次最多取 30 条搜索结果，保存标题、最多 32 KiB 的 Markdown 和修改时间。正文可能含私人链接、行内标签和附件引用，不读取附件文件。标签范围和笔记 ID 会做哈希处理，重复采集时更新原记录。匹配笔记过多时可能遗漏较早的修改，建议使用专用标签。

安装前可检查[清单](connector.json)、[读取范围](local_scope.py)、[插件入口](../../shared/macnotes/collect.py)和[快照写入逻辑](../../shared/snapshots/publish.py)。Python 以当前用户权限运行。命令失败或返回格式无法识别时整轮不写入。在「已安装」中停止采集。移除标签、加锁笔记或停止采集后，已保存的记录仍会保留。
