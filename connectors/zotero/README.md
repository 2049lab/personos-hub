# Zotero

Reads up to 150 recently modified top-level items in My Library. Includes books and chapters, conference papers, journal, magazine and newspaper articles, preprints, reports, theses and web pages. Saves title, creator summary, publication, date, DOI, tags, abstract and modification time. Excludes groups, notes, annotations, files and personal extra fields.

Create a [private key](https://www.zotero.org/settings/keys/new) with read access to your personal library. Leave file, note, group and write access off. The worker checks the key’s user ID and library permission before listing items and verifies each item belongs to that personal library.

In **Connectors → PersonOS Hub**, review the [Python worker](../../shared/reading/collect.py), install **Zotero** and select **Connect**. The worker runs with your user permissions. The Mac stores the credential in Keychain. It sends read-only requests to the official service and scopes records by the authenticated account ID.

While running, the Mac checks up to three pages of 50 items every 15 minutes. Stable item IDs prevent duplicate copies. Older changes outside the window can be missed. A failed run publishes nothing. Stop in **Installed** and revoke the credential at the service. Saved items remain even after deletion upstream.

[Authentication](https://www.zotero.org/support/dev/web_api/v3/syncing) · [API reference](https://www.zotero.org/support/dev/web_api/v3/basics) · [Manifest](connector.json)

## 中文指南

按修改时间倒序读取个人文库最近 150 条匹配的顶层条目，涵盖书籍、章节、会议论文、期刊及报刊文章、预印本、报告、学位论文和网页。保存标题、作者摘要、出版物、日期、DOI、标签、摘要及修改时间。排除群组、笔记、批注、附件和附加字段。

在 Zotero [创建私有密钥](https://www.zotero.org/settings/keys/new)，只开启个人文库读取权限。无需文件、笔记、群组或写入权限。插件先检查密钥对应的用户 ID 和文库权限，再逐条核对个人文库归属。

在「连接器 → PersonOS Hub」查看 [Python 插件](../../shared/reading/collect.py)，安装 **Zotero** 后点「连接」。插件以当前用户权限运行，凭据保存在本机钥匙串。插件只向官方服务发送读取请求，按接口返回的账号 ID 区分账号。

Mac 运行时每 15 分钟复查最多三页，每页 50 项，按原始条目 ID 去重。超出范围的变更可能遗漏。采集失败时不会写入本轮数据。在「已安装」中停止采集，并在服务端撤销凭据。上游删除内容后，已保存的记录仍会保留。

[授权说明](https://www.zotero.org/support/dev/web_api/v3/syncing) · [官方接口](https://www.zotero.org/support/dev/web_api/v3/basics) · [安装清单](connector.json)
