# Figma

Sync comments and replies from one authorized Figma file. This includes other participants’ messages. Obtain permission to retain the discussion before connecting.

1. Create your own [personal access token](https://developers.figma.com/docs/rest-api/personal-access-tokens/) with `current_user:read` and `file_comments:read`. A token may have access to multiple files. The worker requests comments only for the file key you supply.
2. Review the [worker](../../shared/teamdocs/teamdocs.py) and [manifest](connector.json). It runs with your Mac user permissions. Install **Figma** in PersonOS Hub and choose **Connect**. Enter the token and file key. For a link containing `/design/KEY/Title`, enter only `KEY`. The host stores the token in Keychain.
3. Each run checks [your account](https://developers.figma.com/docs/rest-api/users-endpoints/) and reads the [file comments](https://developers.figma.com/docs/rest-api/comments-endpoints/). Figma returns the thread list in one response. The worker checks every file key and saves text, author handle, creation time and resolution status for up to 100 recent posts. No design nodes, images or reactions are saved.

Retries and edits reuse the account, file and comment IDs. Changes outside this window may be missed. Over 10,000 comments, responses over 8 MiB, rate limits or lost access stop the run without publishing. Reconnect to change files or renew a token. Stop in **Installed** and revoke the token in Figma. Earlier records remain.

## 中文指南

定时同步一个获准 Figma 文件的评论和回复，包含其他参与者的消息。请先取得保存讨论内容的许可。

1. 创建自己的[个人访问令牌](https://developers.figma.com/docs/rest-api/personal-access-tokens/)，仅授予 `current_user:read` 和 `file_comments:read`。令牌可能有权读取多个文件，插件只查询你指定的文件。
2. 检查[代码](../../shared/teamdocs/teamdocs.py)和[清单](connector.json)。插件以当前 Mac 用户权限运行。在 PersonOS Hub 安装 **Figma**，点「连接」，填写令牌和文件 Key。链接含 `/design/KEY/Title` 时只填 `KEY`。宿主将令牌存入钥匙串。
3. 每轮确认账号后读取[文件评论](https://developers.figma.com/docs/rest-api/comments-endpoints/)。接口一次返回完整评论列表。插件逐条核对文件 Key，保存最近 100 条中的正文、作者昵称、创建时间及解决状态，不保存设计节点、图片或表情回应。

同一账号和文件按评论 ID 去重，编辑沿用原 ID。窗口外的修改可能漏采。超过 10,000 条评论、响应大于 8 MiB、限流或权限失效时不写入。更换文件或令牌时重新连接。在「已安装」停用并在 Figma 撤销令牌，已保存的记录会保留。
