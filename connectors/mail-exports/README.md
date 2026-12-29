[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# Mail exports

**EML · MBOX** · macOS · Selected folder

Save individual EML messages from [Gmail](https://support.google.com/mail/answer/9261412?hl=en), [Outlook](https://support.microsoft.com/en-us/outlook/mail/save-an-outlook-message-as-a-eml-file-a-pdf-file-or-as-a-draft) or [Zoho Mail](https://www.zoho.com/mail/help/import-export-emails.html). Unzip archives elsewhere first. A regular MBOX file can contain multiple messages.

PersonOS saves the subject, sender, recipients, message text and available date. It skips attachments. Keep large mailboxes in small batches. A mailbox directory or ZIP will be skipped.

## Start and stop

Install this profile in the marketplace, then select a dedicated folder. PersonOS checks its top level every minute while running. Only place finished exports there, up to 20 MiB per file. It never signs in to the source. Stop collection in the marketplace to revoke folder access. Saved records remain in the library.

## 中文指南

从 Gmail、Outlook 或 Zoho Mail 导出 EML。MBOX 须为普通文件，每封邮件各存一条，保留主题、发件人、收件人、正文和可识别的日期，跳过附件。请先解压，大邮箱分批导出。

在 Mac 插件市场安装「邮件导出文件」后选择专用文件夹。仅放入已导出完成的普通文件，每份不超过 20 MiB。PersonOS 运行期间每分钟检查目录第一层，不登录云账号。点「停止采集」撤销目录授权，已保存记录保留在资料库中。

[返回采集器目录](../../README.zh-CN.md)
