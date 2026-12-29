[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# File import

Turn an export into individual records on your Mac. Supported sources include mail, text messages, notes, bookmarks, calendars, contacts, transcripts, health summaries and tables.

## Get started

1. Press **⌘I** in PersonOS and choose the source format before selecting your file. For example, choose **Mail** to split an MBOX archive into messages.
2. Check the preview for new, updated, duplicate and skipped records. Confirm to save the batch.

## What gets saved

Each format has its own rules. Mail imports skip attachments. Tables include every column, so remove sensitive fields before importing. Your original file stays in place. Cancelling a running import keeps records already saved. PersonOS reads the export once. Select it again to import later changes.

[Supported formats](mac/ImportFormat.swift) · [Parser tests](tests/ImportFormatCheck.swift) · [Local folders](../local-folder/README.md)

## 中文指南

### 导入步骤

1. 在 Mac 上按 **⌘I**，先选格式，再选文件。例如选择「邮件」可以把一个 MBOX 文件拆成多封邮件。
2. 核对预览中的新增、更新、重复和跳过数量，再确认导入。

### 保存与停止

邮件导入跳过附件。表格导入会读取所有列，请先移除敏感信息。取消导入后，已经写入的记录会保留，原文件不变。导入结束后不会继续监听，持续跟踪目录请用[本地文件夹](../local-folder/README.md#中文指南)。

[返回采集器目录](../../README.zh-CN.md)
