# Fathom

Generate a personal [API key](https://developers.fathom.ai/quickstart) in User Settings → API Access. Also enter **your own recording email**. A key may see shared meetings. Fathom does not verify the supplied address as the key owner, so check it carefully.

The worker requests [meetings](https://developers.fathom.ai/api-reference/meetings/list-meetings) created in the last seven days for that recorder and checks the returned email. It reads the [first 10](https://developers.fathom.ai/faq) and saves completed recordings by recording ID, title, recording times and available summary. Summaries can contain names and confidential discussions. No transcript, recording file, share URL or attendee field is saved separately.

In **Connectors → PersonOS Hub**, review the [Python worker](../../shared/workaccounts/workaccounts.py) and [manifest](connector.json), install **Fathom** and choose **Connect**. It runs as your Mac user. The Mac stores the credential in Keychain.

Every 15 minutes the worker checks one page again. Returned edits reuse record IDs. Older or removed items may fall outside the page and remain saved. A failed run publishes nothing. Reconnect after expiry or to change accounts. Stop in **Installed** and revoke the credential at the provider.

## 中文指南

在 User Settings → API Access 创建[个人 API 密钥](https://developers.fathom.ai/quickstart)，另填**本人录制会议的邮箱**。密钥可能看到团队分享的会议。接口不能核实输入邮箱是否属于密钥持有人，请仔细核对。

只读最近七天内创建、由指定邮箱录制的[会议](https://developers.fathom.ai/api-reference/meetings/list-meetings)，核对返回的录制人邮箱。检查[首批 10 条](https://developers.fathom.ai/faq)，保存已结束录制的 ID、标题、起止时间和可用摘要。摘要可能包含姓名和保密讨论。不会单独保存转写、录音文件、分享链接或参会人字段。

在「连接器 → PersonOS Hub」查看 [Python 插件代码](../../shared/workaccounts/workaccounts.py)和[安装清单](connector.json)，安装 **Fathom** 后点「连接」。插件以当前 Mac 用户权限运行，凭证保存在本机钥匙串。

每 15 分钟重新检查一页。返回的修改沿用原记录 ID，超出页面或已移除的旧记录会保留。失败时不写入。凭证失效或需要切换账号时请重新连接。在「已安装」中停止采集，并在服务端撤销凭证。
