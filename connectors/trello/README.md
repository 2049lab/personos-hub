# Trello

Install **Trello** from the default PersonOS Hub on a Mac with browser sign-in. Choose **Connect**, sign in to Atlassian and review access to your account and Trello boards. Return to PersonOS, check the preview and allow collection.

PersonOS checks up to 100 search results for your account every 15 minutes while running. It keeps unarchived cards where you are a member. Each record includes the title, up to 4,096 characters of the description, card link, latest activity time, completion status and due date when present. Cards outside the search window may be missed.

The Mac connects to the [Trello MCP service](https://mcp.trello.com) using the browser grant. It keeps credentials in Keychain and handles renewal locally. Manual connections use the separate [REST worker](../../shared/snapshots/apps.py). The worker never receives browser credentials.

Stop collection in **Installed**. Revoke the grant at Atlassian to end service access. Saved records remain.

[Manifest](connector.json) · [Collection preview](disclosure.json)

## 中文指南

在支持浏览器授权的 Mac 客户端上，从默认市场安装 **Trello**。点「连接」，在浏览器登录 Atlassian 并核对账号和看板的读取权限。回到 PersonOS 查看采集范围，点「允许采集」。

客户端运行时每 15 分钟检查一次，每次最多检查 100 条搜索结果，仅保存你是成员的未归档卡片。记录包括标题、说明前 4,096 字、卡片链接、最近活动时间、完成状态和已有的截止日期。超出范围的卡片可能遗漏。

浏览器授权后，Mac 通过 [Trello MCP 服务](https://mcp.trello.com)读取卡片，在本机钥匙串保存凭据并处理续期。手动连接使用单独的 [REST 采集器](../../shared/snapshots/apps.py)，不接收浏览器授权凭据。

在「已安装」中停止采集。如需撤销服务端授权，请前往 Atlassian。已保存的记录会保留。

[安装清单](connector.json) · [采集预览](disclosure.json)
