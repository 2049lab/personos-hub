[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# Mail exports

**EML · MBOX** · macOS · Selected folder

Save individual EML messages from [Gmail](https://support.google.com/mail/answer/9261412?hl=en), [Outlook](https://support.microsoft.com/en-us/outlook/mail/save-an-outlook-message-as-a-eml-file-a-pdf-file-or-as-a-draft) or [Zoho Mail](https://www.zoho.com/mail/help/import-export-emails.html). You can also use a regular `.mbox` file containing one or more messages. Unzip archives elsewhere first. PersonOS skips mailbox directories.

PersonOS saves one record per message with the subject, sender, recipients, readable body and available date. It skips attachments. **If any message contains only attachments, lacks a readable body or fails to parse, the entire MBOX file is skipped.** PersonOS continues with other files in the folder.

Each file must fit within 20 MiB, including attachments. Each MBOX can contain up to 2,000 messages. Each saved record can hold up to 512 KiB of text. Split large mailboxes before importing.

## Start and stop

Install this profile in the marketplace and select a dedicated folder. Place finished EML or MBOX files directly in it. While running, PersonOS checks the folder every minute, skips hidden files and subfolders, and never signs in to your mail account. Stop collection in the marketplace to revoke folder access. Saved records remain in the library.

## 中文指南

从 Gmail、Outlook 或 Zoho Mail 导出单封 EML，也可使用包含一封或多封邮件的 `.mbox` 普通文件。压缩包请先在其他目录解压。PersonOS 会跳过邮箱目录。

每封邮件保存一条记录，保留主题、发件人、收件人、可读正文和可识别的日期，跳过附件。**只要有一封邮件仅含附件、没有可读正文或解析失败，整份 MBOX 文件都会跳过。** 同一文件夹中的其他文件照常处理。

每份文件连同附件不超过 20 MiB。每份 MBOX 最多 2,000 封邮件，每条记录的文字上限为 512 KiB。大邮箱请分批导出。

在 Mac 插件市场安装「邮件导出文件」后选择专用文件夹，将导出完成的 EML 或 MBOX 文件直接放入其中。PersonOS 运行期间每分钟检查一次，跳过隐藏文件和子目录，无需登录邮箱账号。点「停止采集」撤销目录授权，已保存记录保留在资料库中。

[返回采集器目录](../../README.zh-CN.md)
