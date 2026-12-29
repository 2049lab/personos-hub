[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# Note exports

**MD · MARKDOWN · ENEX** · macOS · Selected folder

Choose Markdown in [Notion](https://www.notion.com/help/export-your-content) or [Google Docs](https://support.google.com/docs/answer/12014036?hl=en), or ENEX in [Evernote](https://help.evernote.com/hc/en-us/articles/209005557-Export-Notes-and-Notebooks-as-ENEX-or-HTML). Extract selected pages from a ZIP first. For a Notion database CSV, use [table exports](../table-exports/README.md).

A Markdown file becomes one text record including its markup. Changing the text creates a new record. Each ENEX note contributes its text and available creation date. The reader skips embedded resources and never follows links.

## Start and stop

Install this profile in the marketplace, then select a dedicated folder. PersonOS checks its top level every minute while running. Only place finished exports there, up to 20 MiB per file. It never signs in to the source. Stop collection in the marketplace to revoke folder access. Saved records remain in the library.

## 中文指南

从 Notion 或 Google 文档下载 Markdown，或从 Evernote 导出 ENEX。先解压，选择需要的页面。Markdown 保留原始标记，正文修改后会生成新记录。ENEX 按笔记拆分，保留正文与可识别的创建时间，跳过附件。

在 Mac 插件市场安装「笔记导出文件」后选择专用文件夹。仅放入已导出完成的普通文件，每份不超过 20 MiB。PersonOS 运行期间每分钟检查目录第一层，不登录云账号。点「停止采集」撤销目录授权，已保存记录保留在资料库中。

[返回采集器目录](../../README.zh-CN.md)
