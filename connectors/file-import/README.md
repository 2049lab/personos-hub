[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# File import

Turn an export into individual records on your Mac. Supported sources include mail, text messages, notes, bookmarks, calendars, contacts, transcripts, health summaries and tables.

## Get started

1. Press **⌘I** in PersonOS and choose the source format before selecting your file. For example, choose **Mail** to split an MBOX archive into messages.
2. Check the preview for new, updated, duplicate and skipped records. Confirm to save the batch.

## What gets saved

- **Mail** saves the readable body and skips attachments. Use a regular `.mbox` file with one or more messages. If any message has no readable body, including an attachment-only message, or fails to parse, PersonOS skips the entire MBOX file.
- **Calendar** skips events marked `STATUS:CANCELLED` in an ICS file. Later cancellations or omissions leave previously saved records in place.
- **Tables** include every column. Remove sensitive fields before importing.

These exports are limited to 20 MiB per file, including attachments, and 2,000 records per file. Health XML has a separate file limit of 128 MiB. Each record can hold up to 512 KiB of text. A whole SRT or WebVTT transcript counts as one record.

PersonOS reads the export once and leaves your original file unchanged. Cancelling an import keeps records already saved. To import later exports automatically, [choose a folder by format](../../README.md#import-a-folder-by-format). To save copies of the files themselves, use [Local folders](../local-folder/README.md).

[Supported formats](mac/ImportFormat.swift) · [Parser tests](tests/ImportFormatCheck.swift)

## 中文指南

### 导入步骤

1. 在 Mac 上按 **⌘I**，先选格式，再选文件。例如选择「邮件」可以把一个 MBOX 文件拆成多封邮件。
2. 核对预览中的新增、更新、重复和跳过数量，再确认导入。

### 保存与停止

- **邮件**保留可读正文，跳过附件。请选择包含一封或多封邮件的 `.mbox` 普通文件。只要有一封邮件仅含附件、没有可读正文或解析失败，整份 MBOX 文件都会跳过。
- **日历**跳过 ICS 中标记为 `STATUS:CANCELLED` 的日程。后续取消或移除日程不会自动删除已保存的记录。
- **表格**会读取所有列，请先移除敏感信息。

上述导出文件连同附件每份不超过 20 MiB，最多 2,000 条记录。健康数据 XML 的文件上限为 128 MiB。每条记录的文字上限为 512 KiB，整份 SRT 或 WebVTT 字幕算一条记录。

文件只读取一次，原文件不变。取消导入后，已经写入的记录会保留。后续导出想自动拆分成记录，可[按格式导入文件夹](../../README.zh-CN.md#按格式导入文件夹)。需要保存文件副本时，请用[本地文件夹](../local-folder/README.md#中文指南)。

[返回采集器目录](../../README.zh-CN.md)
