[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# Google Meet

Track up to 50 recent conference records visible to your account. Each entry is titled “Google Meet” and contains a space identifier, a start time and an end time or ongoing status. The worker skips meeting titles, transcripts and participant lists. Visibility does not establish that you attended.

Install the [Google Workspace CLI](https://github.com/googleworkspace/cli). Enable the [service API](https://developers.google.com/workspace/meet/api/reference/rest/v2/conferenceRecords/list) and [Drive API](https://developers.google.com/workspace/drive/api/reference/rest/v3/about/get). Authorize the CLI with the read scopes `https://www.googleapis.com/auth/meetings.space.readonly` and `https://www.googleapis.com/auth/drive.metadata.readonly`. Drive checks the signed-in identity and, for a document, the modification time and version. Check your organization's archiving rules first.

Install the package and enter the primary Google email in PersonOS. While open, the Mac checks every 15 minutes. It rejects an account change or mixed file versions. Large responses above 8 MiB and records above the snapshot limit are rejected. A bounded window can miss older entries or fast changes. Disconnect to stop checks. Existing records remain. Revoke CLI consent separately in your Google account.

## 中文指南

保存账号可见的最近 50 条会议记录。标题统一为「Google Meet」，内容只有空间标识、开始时间、结束时间或进行中状态。不采集会议名称、转写和参会人，无法判断你是否出席。

先为 Google Workspace CLI 授予上面列出的只读权限。安装后填写已登录的主邮箱。运行期间每 15 分钟检查一次，每次校验账号。断开会停止后续读取，保留已导入记录。如需撤销 CLI 授权，请在 Google 账号中操作。
