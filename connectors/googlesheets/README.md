[PersonOS Hub](../../README.md) · [Manifest](connector.json) · [简体中文](#中文指南)

# Google Sheets

Enter one spreadsheet ID and one rectangular A1 range such as Sheet1!A1:F30. Read the formatted values in that range, up to 500 rows and 30 columns. For files, copy the ID between /d/ and the next slash in the editor URL.

If the range is blank, the check adds nothing and leaves previous imports intact. Zero and FALSE count as values.

Install the [Google Workspace CLI](https://github.com/googleworkspace/cli). Enable the [service API](https://developers.google.com/workspace/sheets/api/reference/rest/v4/spreadsheets.values/get) and [Drive API](https://developers.google.com/workspace/drive/api/reference/rest/v3/about/get). Authorize the CLI with the read scopes `https://www.googleapis.com/auth/spreadsheets.readonly` and `https://www.googleapis.com/auth/drive.metadata.readonly`. Drive checks the signed-in identity and, for a document, the modification time and version. Check your organization's archiving rules first.

Install the package and enter the primary Google email in PersonOS. While open, the Mac checks every 15 minutes. It rejects an account change or mixed file versions. Large responses above 8 MiB and records above the snapshot limit are rejected. A bounded window can miss older entries or fast changes. Disconnect to stop checks. Existing records remain. Revoke CLI consent separately in your Google account.

## 中文指南

填写一份表格的 ID 和明确范围，如 Sheet1!A1:F30。只读取此范围内的显示值，最多 500 行、30 列。

如果所选范围全为空白，本轮跳过，保留已导入的内容。数字 0 和布尔值 FALSE 会正常保存。

先为 Google Workspace CLI 授予上面列出的只读权限。安装后填写已登录的主邮箱。运行期间每 15 分钟检查一次，每次校验账号。断开会停止后续读取，保留已导入记录。如需撤销 CLI 授权，请在 Google 账号中操作。
