# Airtable

Sync the newest 100 records created in the last seven days in one selected table. This includes rows added by collaborators. Choose a dedicated table whose fields you may retain.

1. Create a [personal access token](https://support.airtable.com/docs/creating-personal-access-tokens) scoped to `data.records:read` on a single base. That grant covers the base. The worker reads one table. Find the [base ID and table ID](https://support.airtable.com/docs/finding-airtable-ids) in Airtable.
2. Review the [worker](../../shared/teamdocs/teamdocs.py) and [manifest](connector.json). It runs with your Mac user permissions. Install **Airtable** in PersonOS Hub and choose **Connect**. Enter your token, base ID (`app…`) and table ID (`tbl…`). Use IDs, without a URL, table name or view ID. The host stores the token in Keychain.
3. Each run checks [your account](https://airtable.com/developers/web/api/get-user-id-scopes) and [lists matching records](https://airtable.com/developers/web/api/list-records) with a fixed creation-time filter. The worker saves creation time and up to 20 populated text, number or boolean fields per row, in field-name order. Text is capped at 1,000 characters per value. Arrays, objects and attachment data are omitted.

Retries and edits reuse the account, base, table and record IDs. Edits to older rows can be missed. More than four pages of 100 matches, a rate limit or lost access stops the run without publishing. Reconnect to change tables or renew a token. Stop in **Installed** and revoke the token in Airtable. Earlier records remain.

## 中文指南

定时同步指定表中近七天新建的最近 100 行，包含协作者添加的记录。建议选择允许保存全部字段的专用表。

1. 为一个 Base 创建[个人访问令牌](https://support.airtable.com/docs/creating-personal-access-tokens)，只授权 `data.records:read`。该权限覆盖整个 Base，插件只读取一张指定表。查看[如何找到 Base 和表的 ID](https://support.airtable.com/docs/finding-airtable-ids)。
2. 检查[代码](../../shared/teamdocs/teamdocs.py)和[清单](connector.json)。插件以当前 Mac 用户权限运行。在 PersonOS Hub 安装 **Airtable**，点「连接」，填写令牌、Base ID（`app…`）和 Table ID（`tbl…`），不填网址、表名或视图 ID。宿主将令牌存入钥匙串。
3. 每轮确认账号后按创建时间[筛选记录](https://airtable.com/developers/web/api/list-records)。每行保存创建时间，按字段名排序取最多 20 个非空文本、数字或布尔值，每个文本最多 1,000 个字符。数组、对象及附件信息不写入。

同一账号和表按记录 ID 去重，编辑沿用原 ID。旧记录的修改可能漏采。超过四页（每页 100 条）、限流或授权失效时不写入。更换表或令牌时重新连接。在「已安装」停用并在 Airtable 撤销令牌，已保存的记录会保留。
