# 滴答清单

Read your open tasks and completions from the last seven days. No file exports, agent or CLI required. For TickTick accounts install the separate TickTick connector.

## Connect

1. On the [DIDA website](https://help.dida365.com/articles/7464976698707017728), open **Settings → Account and Security → API token**. Create a personal token for this account. It may allow writes. If using an OAuth access token, request only `tasks:read`.
2. In **Connectors → PersonOS Hub**, review the [worker](../../shared/dida/account_scope.py) and [manifest](connector.json), install **滴答清单** and choose **Connect**. Python runs with your Mac user permissions.
3. Paste the token without a Bearer prefix. Pick a unique account label. The Mac stores the token in Keychain. The worker hashes the label to separate accounts because these queries do not return an immutable account ID. Keep the label when renewing the token and change it when switching accounts.

## What gets saved

Every 15 minutes while PersonOS runs, the worker sends two read-only POST searches to `api.dida365.com` and checks list membership with GET. Each search covers up to 200 results across accessible lists, including shared ones. In addition to the inbox, the first 20 distinct lists encountered are checked. Lists with other members contribute only tasks explicitly assigned to the signed-in member. A completion describes a task’s status. Another member may have checked it off.

The worker saves titles, task IDs, status and available start and due dates. It skips notes, abandoned tasks, descriptions, checklist contents and member details.

**Timeline dates.** An open task has no reliable edit time. Each day the plugin sees it, it moves the same record to local midnight on that day, even if the task is unchanged. Each completion gets a separate record with the actual completion time. The last open snapshot remains. Editing a completion time can create another record.

Items outside the limits and changes between checks may be missed. Failures publish nothing. Reconnect if the token expires. Stop in **Installed** and revoke the token at the source. Saved records remain even if the task leaves a list.

[Open API](https://developer.dida365.com/docs#/openapi) · [Official CLI and endpoint mapping](https://www.npmjs.com/package/@suibiji/dida-cli) · [Terms for distributing related services](https://www.dida365.com/tos)

## 中文指南

读取当前待办和近七天的完成记录。无需导出、安装 CLI 或调用 Agent。使用 TickTick 账号时，请安装单独的 **TickTick** 连接器。

1. 按[滴答清单官方说明](https://help.dida365.com/articles/7464976698707017728)，在网页版「设置 → 账户与安全 → API 口令」创建口令。个人令牌可能也允许写入。使用 OAuth 访问令牌时只需 `tasks:read` 权限。
2. 在「连接器 → PersonOS Hub」查看[插件代码](../../shared/dida/account_scope.py)和[安装清单](connector.json)，安装 **滴答清单** 后点「连接」。Python 插件以当前 Mac 用户权限运行。
3. 填入令牌本身，省略 Bearer 前缀。填写固定的账号代号，令牌保存在本机钥匙串。接口不返回稳定的账号 ID，插件以代号的哈希区分账号。同一账号换令牌时保持原代号，切换账号时换用新代号。

PersonOS 运行时每 15 分钟向 `api.dida365.com` 发送两次只读 POST 查询，用 GET 确认清单成员。每项查询最多返回 200 条，范围包括可访问的共享清单。除收集箱外，每轮检查最先遇到的 20 个不同清单。有其他成员时只保存明确分配给本人的任务。完成状态可能由协作者勾选。

保存标题、任务 ID、状态及已有的开始时间和截止时间。跳过笔记、已放弃任务、描述、检查项内容及成员资料。

**时间线上的日期。** 未完成任务缺少可靠的编辑时间。每次跨日再次采集时，即使任务没有变化，原记录也会移到本机采集当天的零点。每次完成会按实际完成时间另存一条，最近一次未完成的记录仍会保留。修改完成时间可能产生另一条记录。

超出范围或两次检查之间的变化可能遗漏。失败时整批不写入。令牌过期需重新连接。可在「已安装」中停止采集，并在服务端撤销令牌。已保存的记录会保留，即使任务已从清单移除。

[官方接口文档](https://developer.dida365.com/docs#/openapi)
