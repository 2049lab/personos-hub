[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# Google Chat

Enter a single space ID without the spaces/ prefix. Read text from the latest 50 messages. When Google omits the sender’s display name, the title is “Google Chat”. No attachment downloads. Select only a space you may archive.

Install the [Google Workspace CLI](https://github.com/googleworkspace/cli). Enable the [service API](https://developers.google.com/workspace/chat/api/reference/rest/v1/spaces.messages/list) and [Drive API](https://developers.google.com/workspace/drive/api/reference/rest/v3/about/get). Authorize the CLI with the read scopes `https://www.googleapis.com/auth/chat.messages.readonly` and `https://www.googleapis.com/auth/drive.metadata.readonly`. Drive checks the signed-in identity and, for a document, the modification time and version. Check your organization's archiving rules first.

Install the package and enter the primary Google email in PersonOS. While open, the Mac checks every 15 minutes. It rejects an account change or mixed file versions. Large responses above 8 MiB and records above the snapshot limit are rejected. A bounded window can miss older entries or fast changes. Disconnect to stop checks. Existing records remain. Revoke CLI consent separately in your Google account.

## 中文指南

填写一个有权归档的空间 ID，省略 spaces/ 前缀。读取最近 50 条消息里的文字，跳过附件。Google 未提供发送者显示名时，记录标题使用「Google Chat」。

先为 Google Workspace CLI 授予上面列出的只读权限。安装后填写已登录的主邮箱。运行期间每 15 分钟检查一次，每次校验账号。断开会停止后续读取，保留已导入记录。如需撤销 CLI 授权，请在 Google 账号中操作。
