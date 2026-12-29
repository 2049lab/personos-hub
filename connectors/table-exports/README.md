[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# Table exports

**CSV · TSV** · macOS · Selected folder

Use UTF-8 with one header row and at least two unique, nonempty column names. Each row becomes one record. **Every column is saved.** Remove sensitive fields and unrelated rows outside the selected folder. Identical rows share an ID. Include a unique ID column to preserve distinct events. Editing a row creates a new record.

| Personal records | Export instructions |
| --- | --- |
| Tables and lists | [Google Sheets](https://developers.google.com/workspace/drive/api/guides/ref-export-formats), [Excel](https://support.microsoft.com/en-us/excel/file-formats-supported-in-excel-for-mac), [Notion](https://www.notion.com/help/export-your-content), [Airtable](https://support.airtable.com/articles/5189551686-getting-started-with-airtable-views) |
| Tasks and issues | [Todoist](https://www.todoist.com/help/account-and-billing/security/import-or-export-a-project-as-a-csv-file-in-todoist-YC8YvN), [Linear](https://linear.app/docs/exporting-data), [Trello](https://support.atlassian.com/trello/docs/exporting-data-from-trello/), [Jira](https://support.atlassian.com/jira/kb/exported-csv-does-not-display-properly-in-excel-that-contains-non-english-characters/) |
| Time and spending | [Harvest](https://support.getharvest.com/hc/en-us/articles/31625325401229-Exporting-data), [YNAB](https://support.ynab.com/how-to-export-reflection-data-Bykou09) |

Source exports may include shared tasks, summary rows or custom headers. Keep a single rectangular table. The reader preserves cell text without interpreting service-specific fields.

## Start and stop

Install this profile in the marketplace, then select a dedicated folder. PersonOS checks its top level every minute while running. Only place finished exports there, up to 20 MiB per file. It never signs in to the source. Stop collection in the marketplace to revoke folder access. Saved records remain in the library.

## 中文指南

使用 UTF-8 的 CSV 或 TSV，首行至少两列，列名非空且互不重复。每行保存为一条记录，**所有列都会保存**。先在其他目录移除敏感列、共享数据、汇总行和额外表头。完全相同的行会去重，可添加唯一编号列来区分。修改过的行会另存为新记录。

在 Mac 插件市场安装「表格导出文件」后选择专用文件夹。仅放入已导出完成的普通文件，每份不超过 20 MiB。PersonOS 运行期间每分钟检查目录第一层，不登录云账号。点「停止采集」撤销目录授权，已保存记录保留在资料库中。

[返回采集器目录](../../README.zh-CN.md)
