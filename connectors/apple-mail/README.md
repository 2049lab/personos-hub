[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# Mail

Find a message on your timeline by subject and receipt time. Mail is built into compatible versions of PersonOS for Mac. Use an account already enabled in Mail.

1. Open Mail, then select **Mail** in PersonOS under **Connectors**. Allow macOS Automation access to Mail when prompted.
2. Select up to 16 mailboxes by name. Each record includes the subject, receipt time and a link back to Mail when available. Sender details are optional.
3. Review the selection and enable sync. The first pass covers the last seven days. PersonOS checks for new messages every 15 minutes while running.

The reader skips message bodies and attachments. It uses message IDs for deduplication and builds links for messages with a supported Message-ID. Subjects and sender details may contain private information. Background checks leave Mail closed if you quit it. Open Mail again to resume checks.

Stop syncing in PersonOS or revoke access in **System Settings → Privacy & Security → Automation**. Previously saved records stay in the library.

## 中文指南

### 邮件

在时间线按主题和收件时间查找邮件。支持此功能的 Mac 版 PersonOS 已内置采集器，使用「邮件」中已启用的账号。

1. 打开 Mac 上的「邮件」。在 PersonOS 的「连接器」中选择「邮件」，按系统提示允许自动化访问。
2. 按名称选择最多 16 个邮箱。默认保存主题、收件时间和可用的原邮件链接，需要时再勾选发件人。
3. 核对范围并开启同步。首次读取最近 7 天的邮件，之后在 PersonOS 运行期间每 15 分钟检查新邮件。

采集器不读取正文或附件。邮件标识用于去重，格式符合要求时还会生成返回「邮件」的链接。主题和发件人信息也可能涉及隐私。退出「邮件」后，后台检查不会自动打开它。重新打开「邮件」后可继续同步。

可以在 PersonOS 停止同步，或在「系统设置 → 隐私与安全性 → 自动化」撤销权限。此前保存的记录仍在资料库中。
