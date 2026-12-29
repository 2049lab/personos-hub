# Confluence

Read the 25 most recently modified Confluence Cloud pages **you created**. Each record includes the page title, up to 2,000 characters of the search excerpt when available, and the last modification time. Edits may be by collaborators. No full page bodies, attachments or comments are requested.

1. Create a Confluence [scoped API token](https://support.atlassian.com/atlassian-account/docs/manage-api-tokens-for-your-atlassian-account/) with `read:confluence-user` and `search:confluence`. Find the site's [Cloud ID](https://support.atlassian.com/jira/kb/retrieve-my-atlassian-sites-cloud-id/).
2. Review the [worker](../../shared/teamdocs/teamdocs.py) and [manifest](connector.json). It runs with your Mac user permissions. Install **Confluence** in PersonOS Hub, choose **Connect** and enter your Atlassian email, scoped token and Cloud ID. Enter only the site UUID. The host keeps credentials in Keychain.
3. The worker uses `api.atlassian.com` to read the [current user](https://developer.atlassian.com/cloud/confluence/rest/v1/api-group-users/) and [search](https://developer.atlassian.com/cloud/confluence/rest/v1/api-group-search/) by [creator](https://developer.atlassian.com/cloud/confluence/cql-fields/#creator). It excludes archived spaces and saves only current pages.

Retries and edits reuse the site, account and page IDs. Changes outside the window or pending indexing may be missed. Failed requests publish nothing. Reconnect to change sites or renew an expired token. Stop in **Installed** and revoke the token in Atlassian. Removing pages or disconnecting leaves saved records in place.

## 中文指南

定时读取**本人创建**、最近修改的 25 个 Confluence Cloud 页面。保存页面标题、搜索结果中最多 2,000 个字符的摘要（如有）及最后修改时间。修改也可能来自协作者。不会请求页面全文、附件或评论。

1. 创建 Confluence [限定权限的 API 令牌](https://support.atlassian.com/atlassian-account/docs/manage-api-tokens-for-your-atlassian-account/)，授予 `read:confluence-user` 和 `search:confluence`。查找站点的 [Cloud ID](https://support.atlassian.com/jira/kb/retrieve-my-atlassian-sites-cloud-id/)。
2. 检查[代码](../../shared/teamdocs/teamdocs.py)和[清单](connector.json)。插件以当前 Mac 用户权限运行。在 PersonOS Hub 安装 **Confluence**，点「连接」，填写 Atlassian 邮箱、令牌和 Cloud ID（仅站点 UUID）。宿主将凭据存入钥匙串。
3. 每次通过 `api.atlassian.com` 确认当前账号并按[创建者](https://developer.atlassian.com/cloud/confluence/cql-fields/#creator)进行[搜索](https://developer.atlassian.com/cloud/confluence/rest/v1/api-group-search/)。排除归档空间，只保留当前已发布页面。

同一站点和账号按页面 ID 去重，编辑沿用原 ID。窗口外或尚未建立索引的更新可能漏采。请求失败不写入。切换站点或令牌过期时重新连接。在「已安装」停用并在 Atlassian 撤销令牌。删除页面或断开连接后，已保存的记录仍会保留。
